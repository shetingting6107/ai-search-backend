"""D11: 多轮对话的记忆管理。

为什么需要"记忆"（面试高频）：
    大模型本身是无状态的——每次 API 调用都是"全新的大脑"，
    它天然不记得上一句说了什么。所谓多轮对话，是应用层把
    历史对话塞进每次请求里，"假装"它记得。

本项目的记忆策略（计划书原文：历史摘要 + 最近 5 轮原文）：
    - 最近的对话：原样保留（追问最依赖这部分，细节不能丢）
    - 更早的对话：让模型压缩成一段摘要（省 token）
    - 全部加在一起仍超预算：从最旧的开始再砍（token 计数截断）

为什么不全塞原文：上下文越长 → prompt token 越贵、
    模型越容易被无关内容带偏（业界称为 "lost in the middle"）。

注意：本项目由客户端把历史轮次原样带来，每次请求重新压缩。
    生产里更常见的做法是服务端保存会话和摘要（存 DB），
    只需要补最新一轮——面试时如果被问"你的方案有什么代价"，
    要能答出"每轮多一次摘要调用、长历史重复压缩浪费 token"。
"""
import math

from app.clients.llm import LLMClient
from app.schemas import ChatTurn

MAX_RECENT_TURNS = 5       # 最近 N 轮原文（一轮 = 一问一答 = 两条消息）
MAX_PROMPT_TOKENS = 4000   # 记忆部分（不含当前问题）的 token 预算

SUMMARY_PROMPT = """把下面的多轮对话压缩成一段简洁的摘要，供后续对话参考。
要求：
1. 保留关键事实、结论和未完成的讨论点（用户可能追问它们）
2. 去掉寒暄、重复表达
3. 控制在 200 字以内
4. 只输出摘要文本本身，不要加"摘要："这类前缀

需要压缩的对话：
{turns}
"""


def count_tokens(text: str) -> int:
    """估算一段文本的 token 数。
      精确计数要用 tiktoken（按真实词表切分），这里用估算即可。
      经验值：中文约 1 字 ≈ 1 token，英文约 4 字符 ≈ 1 token。
      本项目问答以中文为主，用一个对中文偏保守的公式即可
      （宁可高估一点，也不要低估导致超预算）。
    """
    count = 0
    for c in text:
        if c.isascii():
            # 按英文0.25，中文1的方式计算token
            count += 0.25
        else:
            count += 1
    return math.ceil(count)

def turns_tokens(turns: list[ChatTurn]) -> int:
    """全部轮次的 token 总量。
    提示：每条消息的 role 字段本身也占几个 token，可以统一加个小开销
    （比如每条 +4），也可以忽略——估算本来就不要求精确。
    """
    count = 0
    for turn in turns:
        if turn.content:
            count += (4 + count_tokens(turn.content))
    return count

def format_turns(turns: list[ChatTurn]) -> str:
    content = ""
    for turn in turns:
        if turn.content:
            if turn.role == "user":
                content += f"用户: {turn.content}\n"
            else:
                content += f"助手: {turn.content}\n"
    return content


async def summarize_turns(llm: LLMClient, turns: list[ChatTurn]) -> str:
    """把一段较早的对话交给模型，压成一段摘要字符串。
      1. 把 turns 格式化成文本（"用户：...\n助手：...\n"循环拼接）
      2. prompt = SUMMARY_PROMPT.replace("{turns}", 上一步的文本)
         ——注意：这里不能用 .format()，想想为什么（D9 踩过的坑）
      3. return await llm.ask(prompt)
    """
    content = format_turns(turns)
    prompt = SUMMARY_PROMPT.replace("{turns}", content)
    return await llm.ask(prompt)


async def compact_history(llm: LLMClient,
                          history: list[ChatTurn]) -> tuple[str, list[ChatTurn]]:
    """记忆压缩主流程。返回 (摘要, 最近轮次原文)。
      1. 先算 turns_tokens(history)，没超 MAX_PROMPT_TOKENS
         → 直接 return ("", history)，一次摘要调用都不浪费
      2. 超了 → 留最近 MAX_RECENT_TURNS 轮原文，
         更早的部分交给 summarize_turns 压成摘要
      3. 兜底：如果"摘要 + 最近轮次"仍超预算，
         从最近轮次的开头逐条砍掉，直到 ≤ 预算
         （至少保留最后 1 轮，否则追问就断了上下文）
    """
    if turns_tokens(history) <= MAX_PROMPT_TOKENS:
        return "", history
    recent_turns = -(MAX_RECENT_TURNS * 2)
    snip = ""
    old_history = history[:recent_turns]
    if old_history:
        snip = await summarize_turns(llm, old_history)
    while recent_turns < -2:
        cost = count_tokens(snip) + turns_tokens(history[recent_turns:])
        if cost <= MAX_PROMPT_TOKENS:
            break
        recent_turns += 2
    return snip, history[recent_turns:]


async def build_user_prompt(llm: LLMClient, question: str,
                            history: list[ChatTurn] | None = None) -> str:
    """拼出最终塞给模型的"用户消息"。
    返回格式示意（摘要为空时省略第一段）：
        【对话摘要】
        用户之前问过 FastAPI 的用法，助手介绍了路由和依赖注入……

        【最近的对话】
        用户：FastAPI 怎么传查询参数？
        助手：用 `?key=value`，函数参数名对应 key……

        【当前问题】
        那路径参数呢？
      1. history 为空 → 原样返回 question（零开销，最常见路径）
      2. summary, recent = await compact_history(llm, history)
      3. 按上面的格式拼接返回（用 f-string 或 join 均可，
         注意空摘要、空 history 的分支）
    """
    if not history:
        return question
    result = ""
    snip, recent = await compact_history(llm, history)
    if snip:
        result += f"【对话摘要】\n{snip}\n"
    result += f"【最近对话】\n{format_turns(recent)}\n"
    result += f"【当前问题】\n{question}"
    return result
