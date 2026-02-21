# Python asyncio 异步编程完全指南

## 目录

1. [asyncio 简介](#1-asyncio-简介)
2. [核心概念](#2-核心概念)
3. [基础语法](#3-基础语法)
4. [协程与任务](#4-协程与任务)
5. [异步迭代器与生成器](#5-异步迭代器与生成器)
6. [异步上下文管理器](#6-异步上下文管理器)
7. [并发控制](#7-并发控制)
8. [实战示例](#8-实战示例)
9. [最佳实践](#9-最佳实践)

---

## 1. asyncio 简介

`asyncio` 是 Python 3.4 引入的标准库，用于编写**异步 IO** 程序。它基于事件循环机制，允许单线程并发执行多个协程，避免阻塞等待。

### 适用场景

- **IO 密集型任务**：网络请求、文件读写、数据库查询
- **高并发服务**：Web 服务器、实时通信、爬虫
- **并发任务调度**：同时执行多个轻量级任务

### 核心优势

- 单线程实现并发，性能接近多线程
- 避免了多线程的锁竞争和 GIL 问题
- 代码简洁，逻辑清晰

---

## 2. 核心概念

### 2.1 事件循环 (Event Loop)

事件循环是 asyncio 的核心，负责调度和执行协程。

```python
import asyncio

# 获取默认事件循环
loop = asyncio.get_event_loop()

# 运行协程
loop.run_until_complete(coro())

# 关闭事件循环
loop.close()
```

### 2.2 协程 (Coroutine)

协程是 asyncio 的基本执行单元，用 `async def` 定义：

```python
async def hello():
    print("Hello")
    await asyncio.sleep(1)
    print("World")
```

### 2.3 任务 (Task)

任务是协程的封装，用于并发调度：

```python
async def main():
    task = asyncio.create_task(hello())
    await task
```

---

## 3. 基础语法

### 3.1 定义协程

```python
import asyncio

# 使用 async def 定义协程
async def my_coroutine():
    print("协程开始")
    await asyncio.sleep(1)  # 模拟耗时操作
    print("协程结束")
    return "结果"
```

### 3.2 运行协程

```python
# 方法1：run() (Python 3.7+)
asyncio.run(my_coroutine())

# 方法2：事件循环
loop = asyncio.get_event_loop()
loop.run_until_complete(my_coroutine())
loop.close()
```

### 3.3 await 关键字

`await` 用于**等待**另一个协程完成，并获取其返回值：

```python
async def step1():
    await asyncio.sleep(1)
    return "Step 1 完成"

async def step2():
    result = await step1()  # 等待 step1 完成
    print(result)

asyncio.run(step2())
```

---

## 4. 协程与任务

### 4.1 创建多个任务

```python
import asyncio

async def task(name, delay):
    print(f"{name} 开始")
    await asyncio.sleep(delay)
    print(f"{name} 结束")
    return f"{name} 结果"

async def main():
    # 创建任务列表
    tasks = [
        asyncio.create_task(task("任务A", 2)),
        asyncio.create_task(task("任务B", 1)),
        asyncio.create_task(task("任务C", 3))
    ]
    
    # 等待所有任务完成
    results = await asyncio.gather(*tasks)
    
    for r in results:
        print(r)

asyncio.run(main())
```

### 4.2 asyncio.gather()

并行执行多个协程，等待全部完成：

```python
async def main():
    results = await asyncio.gather(
        async_func1(),
        async_func2(),
        async_func3()
    )
```

### 4.3 asyncio.wait()

等待多个协程完成，返回 (done, pending) 元组：

```python
async def main():
    tasks = [asyncio.create_task(coro(i)) for i in range(3)]
    done, pending = await asyncio.wait(tasks)
    
    for task in done:
        result = task.result()
        print(result)
```

### 4.4 asyncio.as_completed()

按完成顺序返回结果：

```python
async def main():
    tasks = [async_func(i) for i in range(3)]
    
    for coro in asyncio.as_completed(tasks):
        result = await coro
        print(result)
```

### 4.5 asyncio.create_task() vs asyncio.ensure_future()

```python
# create_task() - Python 3.7+，推荐
task = asyncio.create_task(coro())

# ensure_future() - 更早版本可用
task = asyncio.ensure_future(coro())
```

### 4.6 取消任务

```python
async def main():
    task = asyncio.create_task(long_running_task())
    
    await asyncio.sleep(1)
    task.cancel()  # 取消任务
    
    try:
        await task
    except asyncio.CancelledError:
        print("任务被取消")
```

---

## 5. 异步迭代器与生成器

### 5.1 异步迭代器

```python
class AsyncIterator:
    def __init__(self, data):
        self.data = data
        self.index = 0
    
    def __aiter__(self):
        return self
    
    async def __anext__(self):
        if self.index >= len(self.data):
            raise StopAsyncIteration
        
        item = self.data[self.index]
        self.index += 1
        await asyncio.sleep(0.1)  # 模拟异步操作
        return item

async def main():
    async for item in AsyncIterator([1, 2, 3, 4, 5]):
        print(item)

asyncio.run(main())
```

### 5.2 异步生成器

```python
async def async_generator(data):
    for item in data:
        await asyncio.sleep(0.1)
        yield item

async def main():
    async for item in async_generator([1, 2, 3, 4, 5]):
        print(item)

asyncio.run(main())
```

---

## 6. 异步上下文管理器

### 6.1 定义异步上下文管理器

```python
class AsyncContextManager:
    async def __aenter__(self):
        print("进入上下文")
        await asyncio.sleep(0.1)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        print("退出上下文")
        await asyncio.sleep(0.1)
        return False

async def main():
    async with AsyncContextManager() as cm:
        print("在上下文内执行操作")

asyncio.run(main())
```

### 6.2 asynccontextmanager 装饰器

```python
from contextlib import asynccontextmanager

@asynccontextmanager
async def async_cm():
    print("进入")
    await asyncio.sleep(0.1)
    yield
    await asyncio.sleep(0.1)
    print("退出")

async def main():
    async with async_cm():
        print("执行操作")

asyncio.run(main())
```

---

## 7. 并发控制

### 7.1 Semaphore - 信号量

限制并发数量：

```python
import asyncio

semaphore = asyncio.Semaphore(2)  # 最多2个并发

async def limited_task(id):
    async with semaphore:
        print(f"任务 {id} 开始")
        await asyncio.sleep(1)
        print(f"任务 {id} 结束")

async def main():
    tasks = [limited_task(i) for i in range(5)]
    await asyncio.gather(*tasks)

asyncio.run(main())
```

### 7.2 Lock - 锁

保护共享资源：

```python
lock = asyncio.Lock()
shared_resource = 0

async def safe_increment():
    global shared_resource
    async with lock:
        temp = shared_resource
        await asyncio.sleep(0.1)  # 模拟操作
        shared_resource = temp + 1
        print(f"当前值: {shared_resource}")

async def main():
    tasks = [safe_increment() for _ in range(10)]
    await asyncio.gather(*tasks)

asyncio.run(main())
```

### 7.3 Event - 事件

线程/协程间通信：

```python
event = asyncio.Event()

async def waiter():
    print("等待事件...")
    await event.wait()
    print("事件已触发!")

async def setter():
    await asyncio.sleep(1)
    event.set()

async def main():
    await asyncio.gather(waiter(), setter())

asyncio.run(main())
```

### 7.4 Condition - 条件

更复杂的状态同步：

```python
condition = asyncio.Condition()

async def consumer():
    async with condition:
        await condition.wait()
        print("消费数据")

async def producer():
    async with condition:
        print("生产数据")
        condition.notify()

async def main():
    await asyncio.gather(consumer(), producer())

asyncio.run(main())
```

### 7.5 Queue - 异步队列

生产者-消费者模式：

```python
async def producer(queue):
    for i in range(5):
        await asyncio.sleep(0.5)
        await queue.put(i)
        print(f"生产: {i}")
    await queue.put(None)  # 结束信号

async def consumer(queue):
    while True:
        item = await queue.get()
        if item is None:
            break
        print(f"消费: {item}")

async def main():
    queue = asyncio.Queue()
    await asyncio.gather(producer(queue), consumer(queue))

asyncio.run(main())
```

---

## 8. 实战示例

### 8.1 异步 HTTP 请求

```python
import asyncio
import aiohttp

async def fetch_url(session, url):
    async with session.get(url) as response:
        return await response.text()

async def main():
    urls = [
        "https://example.com",
        "https://python.org",
        "https://github.com"
    ]
    
    async with aiohttp.ClientSession() as session:
        tasks = [fetch_url(session, url) for url in urls]
        results = await asyncio.gather(*tasks)
        
        for url, content in zip(urls, results):
            print(f"{url}: {len(content)} bytes")

asyncio.run(main())
```

### 8.2 异步文件读写

```python
import asyncio
import aiofiles

async def read_file(path):
    async with aiofiles.open(path, 'r') as f:
        return await f.read()

async def write_file(path, content):
    async with aiofiles.open(path, 'w') as f:
        await f.write(content)

async def main():
    await write_file('test.txt', 'Hello, Async!')
    content = await read_file('test.txt')
    print(content)

asyncio.run(main())
```

### 8.3 异步数据库操作

```python
import asyncio
import aiosqlite

async def main():
    # 创建连接
    async with aiosqlite.connect('demo.db') as db:
        # 创建表
        await db.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                name TEXT
            )
        ''')
        
        # 插入数据
        await db.execute('INSERT INTO users (name) VALUES (?)', ('Alice',))
        await db.commit()
        
        # 查询数据
        async with db.execute('SELECT * FROM users') as cursor:
            rows = await cursor.fetchall()
            for row in rows:
                print(row)

asyncio.run(main())
```

### 8.4 限流爬虫

```python
import asyncio
import aiohttp

async def fetch_with_limit(semaphore, session, url):
    async with semaphore:
        print(f"Fetching: {url}")
        async with session.get(url) as response:
            return await response.text()

async def main():
    urls = [f"https://example.com/page/{i}" for i in range(20)]
    semaphore = asyncio.Semaphore(5)  # 限制5个并发
    
    async with aiohttp.ClientSession() as session:
        tasks = [
            fetch_with_limit(semaphore, session, url) 
            for url in urls
        ]
        await asyncio.gather(*tasks)

asyncio.run(main())
```

---

## 9. 最佳实践

### 9.1 使用 asyncio.run()

Python 3.7+ 推荐：

```python
# 推荐
asyncio.run(main())

# 不推荐（老旧方式）
loop = asyncio.get_event_loop()
try:
    loop.run_until_complete(main())
finally:
    loop.close()
```

### 9.2 正确处理异常

```python
async def safe_main():
    try:
        await risky_task()
    except asyncio.CancelledError:
        # 任务被取消时的清理
        raise
    except Exception as e:
        print(f"错误: {e}")

asyncio.run(safe_main())
```

### 9.3 使用 asyncio.timeout() 超时控制

```python
import asyncio

async def main():
    try:
        async with asyncio.timeout(5):  # 5秒超时
            await long_task()
    except asyncio.TimeoutError:
        print("任务超时")

asyncio.run(main())
```

### 9.4 避免阻塞调用

```python
# 不好 - 阻塞事件循环
time.sleep(1)

# 好 - 非阻塞
await asyncio.sleep(1)

# 需要调用阻塞代码时
await asyncio.to_thread(blocking_function)
```

### 9.5 调试技巧

```python
import asyncio

# 启用调试模式
asyncio.run(main(), debug=True)

# 在协程中打印当前任务信息
task = asyncio.current_task()
print(f"当前任务: {task.get_name()}")
```

---

## 附录：常用 API 速查

| API | 说明 |
|---|---|
| `asyncio.run(coro)` | 运行协程（入口） |
| `asyncio.create_task(coro)` | 创建任务 |
| `asyncio.gather(*coros)` | 并行执行 |
| `asyncio.wait(coros)` | 等待完成 |
| `asyncio.sleep(delay)` | 异步睡眠 |
| `asyncio.Semaphore(n)` | 并发限制 |
| `asyncio.Lock()` | 互斥锁 |
| `asyncio.Event()` | 事件 |
| `asyncio.Queue()` | 队列 |
| `asyncio.timeout()` | 超时控制 |

---

*文档创建时间：2026-02-21*
