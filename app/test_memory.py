"""D11 验收：记忆管理（摘要 + 最近 5 轮 + token 截断）。

运行：source .venv/bin/activate && python3 -m app.test_memory
前面 3 个是纯单元测试（FakeLLM，不花一分钱、不调外部 API）；
__main__ 里的多轮对话测试会真实调用 DeepSeek + Tavily。
"""

import asyncio

from app.clients.llm import LLMClient
from app.clients.search import SearchClient
from app.schemas import ChatTurn
from app.services import memory
from app.services.agent import run_agent


class FakeLLM:
    """假模型：记录被调了几次、被喂了什么，返回固定摘要。

    用来验证"没超预算时绝不多花一次摘要调用"。
    """

    def __init__(self):
        self.ask_count = 0
        self.last_prompt = ""

    async def ask(self, prompt: str) -> str:
        self.ask_count += 1
        self.last_prompt = prompt
        return "（测试摘要）用户询问过 FastAPI 的基础用法。"


def make_history(n_pairs: int, content_len: int = 20) -> list[ChatTurn]:
    """造 n_pairs 轮"问+答"的假历史，每条约 content_len 字。"""
    padding = "字" * content_len
    turns = []
    for i in range(n_pairs):
        turns.append(ChatTurn(role="user", content=f"第{i}个问题{padding}"))
        turns.append(ChatTurn(role="assistant", content=f"第{i}个回答{padding}"))
    return turns


def test_count_tokens():
    assert memory.count_tokens("") == 0
    # 中文约 1 字 1 token，10 个汉字的估算应该 ≥ 10（允许保守高估）
    assert memory.count_tokens("一二三四五六七八九十") >= 10
    print("✓ count_tokens 基本正确")


def test_compact_under_budget_no_summary():
    """历史很短 → 摘要应为空、原文全保留，且 FakeLLM 一次都没被调用。"""
    fake = FakeLLM()
    history = make_history(2)
    summary, recent = asyncio.run(memory.compact_history(fake, history))
    assert summary == "", f"短历史不该产生摘要，实际: {summary!r}"
    assert recent == history, "短历史应原样保留全部轮次"
    assert fake.ask_count == 0, "短历史不该触发摘要调用（白烧钱）"
    print("✓ 预算内：零摘要调用，原文全保留")


def test_compact_over_budget_summarizes_old():
    """历史很长 → 老的被压成摘要，最近 MAX_RECENT_TURNS 轮原文保留。"""
    fake = FakeLLM()
    # 造足够长的历史，确保总量远超 MAX_PROMPT_TOKENS
    history = make_history(200, content_len=100)
    summary, recent = asyncio.run(memory.compact_history(fake, history))

    assert fake.ask_count >= 1, "超预算时应调用模型做摘要"
    assert summary != "", "超预算时应产出非空摘要"
    # recent 是轮次（一问一答 = 2 条消息）还是消息数，取决于你的实现——
    # 两种都可以，但要和 compact_history 的 docstring 说的一致
    assert len(recent) <= len(history), "压缩后保留的轮次不可能比原来多"
    # 最后一轮必须保住，否则追问就断了上下文
    assert recent[-1] == history[-1], "必须保留最后一轮原文"
    # 摘要调用里应该真的带了老对话的文本
    assert "第0个问题" in fake.last_prompt or "用户" in fake.last_prompt
    print(f"✓ 超预算：老对话已摘要化，保留最近 {len(recent)} 条消息")


def test_build_prompt_formats():
    fake = FakeLLM()
    history = make_history(2)
    prompt = asyncio.run(
        memory.build_user_prompt(fake, "那路径参数呢？", history))
    assert "那路径参数呢？" in prompt, "当前问题必须在 prompt 里"
    assert "第1个问题" in prompt, "最近的历史原文必须在 prompt 里"

    # 空历史：零开销原样返回
    empty = asyncio.run(memory.build_user_prompt(fake, "你好", []))
    assert empty == "你好", "空历史应原样返回问题本身"
    print("✓ build_user_prompt 拼接格式正确，空历史零开销")


if __name__ == "__main__":
    # test_count_tokens()
    # test_compact_under_budget_no_summary()
    # test_compact_over_budget_summarizes_old()
    # test_build_prompt_formats()

    # 真实链路：两轮追问，验证上下文连贯
    import os
    from dotenv import load_dotenv

    load_dotenv()
    llm = LLMClient(api_key=os.environ["DEEPSEEK_API_KEY"])
    search = SearchClient(api_key=os.environ["TAVILY_API_KEY"])

    async def live_multi_turn():
        print("\n=== 真实多轮测试（调用 DeepSeek + Tavily）===")
        q1 = "FastAPI 是什么？"
        r1 = await run_agent(llm, search, q1)
        print(f"[问1] {q1}\n[答1] {r1.answer[:200]}...\n")

        history = [
            ChatTurn(role="user", content=q1),
            ChatTurn(role="assistant", content=r1.answer),
        ]
        q2 = "那我该学 Flask 还是它？"
        r2 = await run_agent(llm, search, q2, history=history)
        print(f"[问2] {q2}\n[答2] {r2.answer}")
        print("\n（人工判断：回答2是否接住了回答1的话题、比较是否有依据）")

    asyncio.run(live_multi_turn())
