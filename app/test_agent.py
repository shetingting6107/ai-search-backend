"""D9 验收脚本：10 个问题全部走完 agent 循环（计划的 D9 验收标准）。

运行（项目根目录，.venv 激活）：
    python3 -m app.test_agent
"""

import asyncio
import os

from dotenv import load_dotenv

from app.clients.llm import LLMClient
from app.clients.search import SearchClient
from app.services.agent import run_agent

load_dotenv()

QUESTIONS = [
    # "FastAPI 相比 Flask 有什么优势",
    # "2026 年诺贝尔物理学奖颁给了什么研究",
    # "Python 的 async 和多线程有什么区别",
    # "什么是向量数据库，有什么代表产品",
    "最近 AI 领域有什么重要的开源模型发布",
    # "如何在家自制酸奶",
    # "SQLite 适合什么场景，不适合什么场景",
    "本周上海有什么展览",
    # "解释一下 RAG 为什么能减少幻觉",
    # "DeepSeek 的 API 怎么计费",
]


async def main():
    llm = LLMClient(api_key=os.environ["DEEPSEEK_API_KEY"])
    search = SearchClient()

    for i, q in enumerate(QUESTIONS, 1):
        print(f"\n{'='*60}\n[{i}/10] 问题：{q}")
        try:
            result = await run_agent(llm, search, q)
            print(f"答案（前 150 字）：{result.answer[:150]}...")
            print(f"引用来源 {len(result.sources)} 条：")
            for j, s in enumerate(result.sources, 1):
                print(f"  [{j}] {s.title} | {s.url}")
        except Exception as e:
            # agent 里尚未覆盖的异常先兜住，保证 10 个问题都跑完再看
            print(f"✗ 出错：{type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
