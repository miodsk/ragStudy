from langchain_text_splitters import CharacterTextSplitter
from langchain_community.document_loaders import TextLoader
from langchain_community.embeddings import ZhipuAIEmbeddings
from langchain_milvus import BM25BuiltInFunction, Milvus

URI = "http://localhost:19530"

from dotenv import load_dotenv
import os
load_dotenv()
embeddings = ZhipuAIEmbeddings(
        api_key=os.getenv("ZHIPU_API_KEY"),
        model="embedding-3",
    )
vectorstore = Milvus(
    embedding_function=embeddings,
    connection_args={"uri": URI, "token": "root:Milvus", "db_name": "default"},
    index_params={"index_type": "FLAT", "metric_type": "L2"},
    consistency_level="Strong",
    drop_old=False,  # set to True if seeking to drop the collection with that name if it exists
)


def main():
    text_splitter = CharacterTextSplitter(
        separator='\n\n',
        chunk_size=1000,
        chunk_overlap=100,
        length_function=len,
        is_separator_regex=False
    )
    print('文本切分完成！')
    loader = TextLoader("mediumblog1.txt", autodetect_encoding=True)
    document = loader.load()
    texts = text_splitter.split_documents(document)

    print(f"✅ 文本切分完成，共计 {len(texts)} 个文本块")

    # --- 临门一脚：将文档存入 Milvus ---
    print("🚀 正在调用智谱 API 生成向量并存入 G 盘 Milvus...")

    # 这一步会真正触发网络请求和磁盘写入
    vectorstore.add_documents(documents=texts)

    print("✨ 存储完毕")

    # --- 顺便做一个检索测试 ---
    query = "这篇博客主要讲了什么？"
    docs = vectorstore.similarity_search(query, k=1)
    if docs:
        print(f"\n🔍 检索测试成功！最匹配的内容片段：\n{docs[0].page_content[:100]}...")
# 按装订区域中的绿色按钮以运行脚本。
if __name__ == '__main__':
    main()

# 访问 https://www.jetbrains.com/help/pycharm/ 获取 PyCharm 帮助
