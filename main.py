import os
from dotenv import load_dotenv
from operator import itemgetter
from langchain.agents import create_agent
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_deepseek import ChatDeepSeek
from langchain_community.embeddings import ZhipuAIEmbeddings
from langchain_milvus import Milvus
load_dotenv()
print('初始化组件')
embeddings = ZhipuAIEmbeddings(
        api_key=os.getenv("ZHIPU_API_KEY"),
        model="embedding-3",
    )
vectorstore = Milvus(
    embedding_function=embeddings,
    connection_args={"uri": "http://localhost:19530", "token": "root:Milvus", "db_name": "default"},
    index_params={"index_type": "FLAT", "metric_type": "L2"},
    consistency_level="Strong",
    drop_old=False,  # set to True if seeking to drop the collection with that name if it exists
)
retriever = vectorstore.as_retriever(search_kwargs={"k": 3})
llm = ChatDeepSeek(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    model="deepseek-chat",
    temperature=0.1,
)
# agent = create_agent(llm, response_format=)
def format_docs(docs):
    return "\n\n".join([f"文档 {i+1}:\n{doc.page_content}" for i, doc in enumerate(docs)])
prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个文档检索助手。你只能根据提供的上下文（Context）来回答问题。如果你不知道答案，就直说不知道。"),
        ("human", "这是背景资料：\n{context}\n\n我的问题是：{question}"),
    ])
def retrieval_without_lcel(query:str):
    docs = retriever.invoke(input=query)
    if not docs:
        return "⚠️ 没有找到相关文档。"
    context = format_docs(docs)

    print('正在调用 LLM 生成回答...')
    response = llm.invoke(input=prompt.format_prompt(context=context, question=query).to_messages())
    return response.content
def retrieval_with_lcel():
    retrieval_chain = (
        RunnablePassthrough.assign(
            context=itemgetter('question') | retriever | format_docs
        )
        | prompt
        | llm
        | StrOutputParser()
    )
    return retrieval_chain

# 使用方式：
# chain = retrieval_with_lcel()
# answer = chain.invoke("机器学习中的pinecone是什么？")

def main():
    question = "机器学习中的pinecone是什么？"
    user_input = input('你想用哪种方式进行检索？输入1使用传统方式，输入2使用LCE方式：')
    if user_input == '1':
        answer = retrieval_without_lcel(question)
    elif user_input == '2':

        answer = retrieval_with_lcel().invoke({'question': question})
    else:
        print('输入错误，请重新输入！')
        return
    print(f"问题：{question}\n回答：{answer}")
if __name__ == '__main__':
    main()