"""对话业务：/chat 接口背后的逻辑。

路由层(api/chat.py)只负责收发，这里负责干活：
  - answer_question: 非流式回答
  - stream_answer:   流式回答（造生成器）+ 结束后落库

注意 client 是模块级单例：整个应用共用一个 LLMClient，
而不是每次请求新建一个（新建意味着每次重建连接池，浪费且慢）。
"""

import os
import time

from dotenv import load_dotenv

from app.clients.llm import LLMClient
from app.database import log_call

load_dotenv()  # 本模块自己加载 .env，不依赖调用方先加载

client = LLMClient(api_key=os.environ["DEEPSEEK_API_KEY"])


async def answer_question(question: str) -> str:
    return await client.ask(question)


def stream_answer(question: str):
    """返回一个异步生成器（注意本函数本身不是 async——它只负责"造"生成器，
    调用方拿到生成器后由 StreamingResponse 驱动）。

    生成器做两件事：
      1. 逐段 yield SSE 格式的文本（"data: ...\\n\\n"）
      2. 全部发完后，把这次调用的耗时和 token 用量写入 SQLite
    """
    start = time.time()
    stats = {}

    async def gen():
        async for text in client.stream_ask(question, stats):
            yield f"data: {text}\n\n"
        duration_ms = int((time.time() - start) * 1000)
        log_call(question, duration_ms,
                 stats.get("prompt_tokens", 0),
                 stats.get("completion_tokens", 0))

    return gen()
