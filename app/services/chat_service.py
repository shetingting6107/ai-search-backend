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
from app.clients.search import SearchClient
from app.database import log_call
from app.schemas import ChatTurn
from app.services import cache
from app.services.agent import run_agent

load_dotenv()  # 本模块自己加载 .env，不依赖调用方先加载

client = LLMClient(api_key=os.environ["DEEPSEEK_API_KEY"])
# D12：搜索客户端套一层缓存（鸭子类型，agent 无感）
search_client = cache.CachedSearchClient(SearchClient(api_key=os.environ["TAVILY_API_KEY"]))


async def answer_question(question: str,
                          history: list[ChatTurn] | None = None,
                          metrics: dict | None = None) -> str:
    """D11 接入 agent 循环 + 多轮记忆；D12 加答案缓存；D13 加 metrics 透传。

    (D13)：把 metrics 原样传给 run_agent——
    调用方（评测脚本）造一个空 dict 传进来，
    函数返回后里面就被填好了搜索行为数据（D5 stream_ask 的 stats 同款套路）。

    D12 缓存逻辑保持不变（命中直接返回，metrics 里 searched 该记什么？
    ——什么都不用记，调用方通过耗时秒回就能判断是命中）。

    D12 缓存三步：
      1. 带 history 的追问 → 跳过答案缓存直接走 agent
         （同一问题文本、不同上下文，答案就该不同，缓存键区分不了）
      2. 无 history：cache.get_answer(question) 非 None
         → print 缓存命中并直接返回（这就是"重复问题零 LLM 调用"）
      3. 未命中 → run_agent 生成答案，cache.set_answer 存一份再返回
         （只在成功生成后才存；失败的请求不值得缓存）
    """
    if not history:
        cache_result = cache.get_answer(question)
        if cache_result is not None:
            print("缓存命中,重复问题零 LLM 调用")
            return cache_result
    result = await run_agent(client, search_client, question, history, metrics)
    if not history:
        cache.set_answer(question, result.answer)
    return result.answer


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
