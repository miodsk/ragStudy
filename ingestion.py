import asyncio
import os
import ssl
from typing import Any, Dict, List, Optional, Tuple

import certifi
from dotenv import load_dotenv
from langchain_milvus import Milvus
from langchain_deepseek import ChatDeepSeek
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import ZhipuAIEmbeddings
from tavily import TavilyClient
from logger import log_info, log_success, log_warning, log_error, log_header,Colors
load_dotenv()
ssl_context = ssl.create_default_context(cafile=certifi.where())
os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["SSL_CERT_DIR"] = certifi.where()
tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
embedding = ZhipuAIEmbeddings(model="embedding-3",api_key=os.getenv("ZHIPU_API_KEY"),)
milvus = Milvus(
    embedding_function=embedding,       # 1. 嵌入模型（必填）
    collection_name="langchain_doc",    # 2. 集合名称
    connection_args={                    # 3. 连接细节
        "host": "127.0.0.1",
        "port": "19530",
        "user": "",                      # 默认未开启验证可留空
        "password": "",
        "secure": False  ,                # 是否使用 SSL             # 数据库名称，默认为 "default"
    },
    index_params={"index_type": "IVF_FLAT", "metric_type": "L2", "params": {"nlist": 1024}}, # 4. 索引参数
    search_params={"metric_type": "L2", "params": {"nprobe": 10}},                          # 5. 搜索参数
    drop_old=True,                      # 6. 是否覆盖同名集合
    auto_id=True                         # 7. 是否自动生成 ID

)
sem = asyncio.Semaphore(5)
async def tavily_map()-> List[str]:
    res = tavily.map(max_depth=5, url='https://docs.langchain.com/oss/python')
    log_success(f"成功抓取 {len(res['results'])} 个页面")
    filter_urls = [item for item in res['results'] if item.startswith("https://docs.langchain.com")]
    log_info(f"正在过滤 {len(filter_urls)} 个页面...")
    log_success(filter_urls)
    return filter_urls


async def tavily_crawl() -> List[Dict[str, str]]:
    # 1. 抓取原始数据
    res = tavily.crawl(url='https://docs.langchain.com/oss/python', max_depth=5)
    log_success(f"成功抓取 {len(res['results'])} 个页面")

    # 2. 过滤并保留 URL 和 Content
    # 我们不再只返回内容列表，而是返回包含 url 和 raw_content 的字典列表
    filtered_data = [
        {
            "url": item['url'],
            "content": item['raw_content']
        }
        for item in res['results']
        if item['url'].startswith("https://docs.langchain.com") and item.get('raw_content')
    ]

    log_info(f"正在过滤有效页面，剩余: {len(filtered_data)} 个")
    return filtered_data

async def index_documents_async(documents: List[Document],batch_size:int=50):
    log_info(f"正在将文档{len(documents)}到 Milvus 向量数据库中...")
    batches = [documents[i :i+batch_size] for i in range(0, len(documents), batch_size)]
    return batches


async def add_batch(batch: List[Document], batch_num: int):
    async with sem:  # 只有拿到信号量的任务才能执行
        try:
            await milvus.aadd_documents(batch)
            log_success(f"✅ 批次 {batch_num} 写入成功 ({len(batch)} 个文档)")
        except Exception as e:
            log_error(f"❌ 批次 {batch_num} 写入失败: {e}")
async def main():
    log_header("欢迎使用 LangChain 问答系统")

    # 1. 获取带 URL 的数据
    scraped_data = await tavily_crawl()

    log_info("正在处理文档并注入元数据...")
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)

    all_docs = []

    # 2. 遍历每个页面，独立切分并注入 URL
    for item in scraped_data:
        page_url = item['url']
        page_content = item['content']

        # create_documents 的 metadatas 参数可以为每一段文本添加标签
        # 我们为这个页面切出的所有 chunk 都加上同一个 source url
        chunks = text_splitter.split_text(page_content)

        for chunk in chunks:
            doc = Document(
                page_content=chunk,
                metadata={"source": page_url}  # 关键：在这里注入 URL
            )
            all_docs.append(doc)

    log_success(f"文档构建完成，共生成 {len(all_docs)} 个带溯源信息的文本块")

    # 3. 存入 Milvus
    if all_docs:
        batch_size = 50
        batches = [all_docs[i:i + batch_size] for i in range(0, len(all_docs), batch_size)]

        # --- A. 先同步写入第一个 Batch ---
        # 这一步会触发 drop_old 并建立含有 source 字段的 Schema，这是“定海神针”
        log_info("正在初始化集合结构（写入首个批次）...")
        milvus.add_documents(batches[0])  # 同步调用，确保它先跑完

        # --- B. 并发处理剩余 Batch ---
        if len(batches) > 1:
            log_info(f"结构已定型，正在并发写入剩余 {len(batches) - 1} 个批次...")
            tasks = [add_batch(b, i + 1) for i, b in enumerate(batches[1:])]
            await asyncio.gather(*tasks)

        log_success("🏆 恭喜！所有文档已成功存入 Milvus。")


if __name__ == "__main__":
    asyncio.run(main())