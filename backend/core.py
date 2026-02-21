import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from typing import Any,Dict,List,Optional,Tuple
from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain.messages import SystemMessage, HumanMessage, AIMessage,ToolMessage
from langchain.tools import tool
from langchain_core.prompts import ChatMessagePromptTemplate, SystemMessagePromptTemplate, ChatPromptTemplate, \
    HumanMessagePromptTemplate
from langchain_milvus import Milvus
from langchain_deepseek import ChatDeepSeek
from langchain_community.embeddings import ZhipuAIEmbeddings
from logger import log_info, log_success, log_warning, log_error, log_header,Colors

from dotenv import load_dotenv

load_dotenv()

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
    drop_old=False,
    auto_id=True
)
llm = ChatDeepSeek(api_key=os.getenv("DEEPSEEK_API_KEY"),model="deepseek-chat")

@tool(response_format='content_and_artifact')
def search_milvus(search_query: str):
    """在 Milvus 中搜索langchain相关文档以帮助回答用户问题"""
    log_info(f"正在 Milvus 中搜索与 '{search_query}' 相关的文档")
    retrieved_docs = milvus.as_retriever().invoke(search_query, k=4)
    serialized = "\n\n".join(f"Source:{doc.metadata.get('source', '未知')}\n\nContent:{doc.page_content}" for doc in retrieved_docs)
    return serialized,retrieved_docs

def run_llm(user_query:str) -> Dict[str, Any]:
    """使用 LLM 处理用户查询"""
    log_info(f"正在使用 LLM 处理查询: '{user_query}'")
    system_prompt = (
        "你是一个 AI 助手，专门解答关于 LangChain 的问题。你可以调用 search_milvus 工具获取本地文档。"
        "在回答问题前，请先调用 search_milvus 工具获取相关文档，并根据文档内容进行回答。"
        "总是在回答中引用文档来源(source)，以增加答案的可信度。"
        "如果文档中没有相关信息，可以直接回答 '抱歉，我无法找到相关信息。'"
    )
    agent = create_agent(
        model=llm,
        tools=[search_milvus],
        system_prompt=system_prompt
    )
    messages = [{"role": "user", "content": user_query}]
    res = agent.invoke({"messages": messages})
    answer = res["messages"][-1].content
    context_docs=[]
    for message in res["messages"]:
        # 注意：LangChain 的 ToolMessage 属性叫 artifact (没有 s)
        if isinstance(message, ToolMessage) and message.artifact:
            context_docs.extend(message.artifact)  # 使用 extend 把列表合并
    return {"answer": answer, "context_docs": context_docs}

log_header("欢迎使用 LangChain 问答系统")
test_docs = milvus.as_retriever().invoke("LangChain")
print(f"DEBUG: 库里共有数据：{len(test_docs)} 条")
while True:
    query = input("请输入你的问题: ")
    if query.lower() == "exit":
        break
    res = run_llm(query)
    print(f"回答: {res['answer']}")
