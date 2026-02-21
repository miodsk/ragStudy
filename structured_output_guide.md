# LangChain 结构化输出指南

## 什么是结构化输出？

语言模型默认输出纯文本，但很多场景需要结构化数据（如 JSON、Pydantic 对象等）。结构化输出可以将 LLM 的文本响应解析为特定格式。

---

## 两种底层 Provider 原生策略

| 策略 | 说明 |
|------|------|
| **Tool Calling** | 将 schema 定义为工具，模型返回结构化的函数调用 |
| **JSON Mode** | 模型在 JSON 模式下的文本输出 |

---

## 三种使用方式

### 1. `.with_structured_output()` (推荐)

最简单可靠的方式，自动选择底层最佳策略。

```python
from langchain_openai import ChatOpenAI
from langchain_core.pydantic_v1 import BaseModel, Field
from typing import Optional

llm = ChatOpenAI(model="gpt-4", temperature=0)

class Joke(BaseModel):
    """Joke to tell user."""
    setup: str = Field(description="The setup of the joke")
    punchline: str = Field(description="The punchline to the joke")
    rating: Optional[int] = Field(description="How funny the joke is, from 1 to 10")

structured_llm = llm.with_structured_output(Joke)
result = structured_llm.invoke("Tell me a joke about cats")
# 输出: Joke(setup='...', punchline='...', rating=8)
```

**指定底层方法：**

```python
# 强制使用 tool calling（默认）
structured_llm = llm.with_structured_output(Joke)

# 强制使用 JSON mode（需要在 prompt 中说明格式）
structured_llm = llm.with_structured_output(Joke, method="json_mode")
```

**获取原始输出：**

```python
# include_raw=True 返回包含 raw, parsed, parsing_error 的字典
structured_llm = llm.with_structured_output(Joke, include_raw=True)
result = structured_llm.invoke("Tell me a joke")
# result = {"raw": AIMessage, "parsed": Joke(...), "parsing_error": None}
```

---

### 2. Raw Prompting + Output Parser

手动在 prompt 中描述格式，用 Output Parser 解析。

```python
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import PromptTemplate

parser = PydanticOutputParser(pydantic_object=Joke)

prompt = PromptTemplate(
    template="Answer the user query.\n{format_instructions}\n{query}\n",
    input_variables=["query"],
    partial_variables={"format_instructions": parser.get_format_instructions()},
)

chain = prompt | llm | parser
result = chain.invoke({"query": "Tell me a joke"})
```

---

### 3. 直接使用 Output Parser

适合需要细粒度控制的场景。

```python
from langchain_core.output_parsers import JsonOutputParser

parser = JsonOutputParser()
# ... 类似方式使用
```

---

## 实际代码示例

### 示例 1：提取个人信息

```python
from langchain_openai import ChatOpenAI
from langchain_core.pydantic_v1 import BaseModel, Field

llm = ChatOpenAI(model="gpt-4", temperature=0)

class Person(BaseModel):
    name: str = Field(description="人的姓名")
    age: int = Field(description="人的年龄")
    city: str = Field(description="人所在的城市")

structured_llm = llm.with_structured_output(Person)

text = "张三是一个25岁的程序员，住在上海。"
result = structured_llm.invoke(text)
print(result)  # Person(name='张三', age=25, city='上海')
```

### 示例 2：使用 JSON Schema

```python
# 不使用 Pydantic，直接使用 JSON Schema
schema = {
    "name": "joke",
    "description": "A joke response",
    "parameters": {
        "type": "object",
        "properties": {
            "setup": {"type": "string", "description": "The setup of the joke"},
            "punchline": {"type": "string", "description": "The punchline"}
        },
        "required": ["setup", "punchline"]
    }
}

structured_llm = llm.with_structured_output(schema)
result = structured_llm.invoke("Tell me a joke")
# 返回 dict: {"setup": "...", "punchline": "..."}
```

### 示例 3：JSON Mode（需要在 prompt 中指定格式）

```python
structured_llm = llm.with_structured_output(Person, method="json_mode")

# JSON mode 必须在 prompt 中说明格式
result = structured_llm.invoke(
    "李四今年30岁，住在北京。请以JSON格式返回，包含name, age, city字段"
)
```

### 示例 4：使用 Output Parser 解析列表

```python
from langchain_core.output_parsers import CommaSeparatedListOutputParser

parser = CommaSeparatedListOutputParser()
prompt = PromptTemplate(
    template="列出三种水果\n{format_instructions}",
    partial_variables={"format_instructions": parser.get_format_instructions()}
)

chain = prompt | llm | parser
result = chain.invoke({})
print(result)  # ['苹果', '香蕉', '橙子']
```

### 示例 5：处理解析错误

```python
# 使用 include_raw 处理复杂 schema 的解析错误
structured_llm = llm.with_structured_output(Person, include_raw=True)

result = structured_llm.invoke("这是一个无效输入")

if result["parsing_error"]:
    print(f"解析错误: {result['parsing_error']}")
    print(f"原始输出: {result['raw']}")
else:
    print(result["parsed"])
```

---

## 常用 Output Parser 类型

| 解析器 | 用途 |
|--------|------|
| `PydanticOutputParser` | 解析为 Pydantic 对象 |
| `JsonOutputParser` | 解析为 JSON 字典 |
| `StructuredOutputParser` | 基于 JSON Schema |
| `CommaSeparatedListOutputParser` | 解析为列表 |

---

## 如何选择？

| 场景 | 推荐方式 |
|------|----------|
| 模型支持 `with_structured_output()` | 使用该方法 |
| 模型不支持原生结构化 | Raw Prompting + Output Parser |
| 需要复杂验证/转换 | 直接使用 Output Parser |

---

## 参考

- [LangChain 官方文档 - Structured Output](https://python.langchain.com/docs/how_to/structured_output/)
- [LangChain 官方文档 - Output Parsers](https://python.langchain.com/docs/how_to/output_parser_structured/)
