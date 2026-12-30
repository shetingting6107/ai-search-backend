"""D6: 搜索规划——给模型戴上紧箍咒（从 structured.py 迁入 services/ 层，D7）。

为什么需要它：D9 的 agent 循环每一步都要让模型"做决定"（要不要搜索？
搜索词是什么？）。如果模型自由发挥写散文，程序没法解析。所以必须让
模型只按我们规定的 JSON 格式回答。

本模块做三件事：
  1. 用 Pydantic 定义输出格式（QuestionPlan）
  2. 解析模型的 JSON 输出，校验字段
  3. 解析失败自动重试，重试仍失败则"降级"（用默认方案兜底，保证不崩）

验收记录：100 次真实调用，失败率 0%（标准 <5%）。
"""

import json
from datetime import datetime

from pydantic import BaseModel, ValidationError

from app.clients.llm import LLMClient

# 给模型的"格式说明书"。注意：要求里写明"只输出 JSON，不要任何其他文字"——
# 模型很听话，但说明书必须写清楚。
SYSTEM_PROMPT = """你是一个搜索规划助手。今天是{today}，分析用户的问题，决定是否需要联网搜索，并给出搜索词。

严格只输出 JSON（不要输出任何 JSON 以外的文字、不要 markdown 代码块），格式：
{"need_search": true或false, "search_query": "搜索词", "reason": "一句话理由"}

规则：
- need_search: 问题涉及时效性、新闻、事实细节且你不确定答案时为 true，否则 false
- search_query: 优化后的搜索关键词（口语问题改写成检索式），不需要搜索时填空字符串
- 搜索词中如需标注时间，必须使用上方给出的今天日期，禁止出现早于今天的年份
"""


class QuestionPlan(BaseModel):
    """模型的决策结果。Pydantic 会自动校验字段类型：
    need_search 必须是 bool，search_query 必须是 str……
    校验不过会抛 ValidationError（这就是我们的"紧箍咒"）。"""
    need_search: bool
    search_query: str
    reason: str


def make_fallback(question: str) -> QuestionPlan:
    """降级方案：解析彻底失败时使用——不搜索就当需要搜索，用原问题当搜索词。

    设计思想：宁可多搜一次（浪费一点搜索额度），不能让整个流程崩掉。
    D19 的容错降级是同一思路。
    """
    return QuestionPlan(need_search=True, search_query=question, reason="降级：解析失败，使用原问题搜索")


async def plan_question(client: LLMClient, question: str, max_retries: int = 2) -> QuestionPlan:
    """核心函数：问模型 → 解析 → 失败重试 → 再失败降级。
      1. 循环 max_retries + 1 次（首次 + 重试）
      2. 解析成功 → 直接 return
      3. 循环结束还没成功 → return make_fallback(question)
    """
    for _ in range(max_retries + 1):
        try:
            prompt = (SYSTEM_PROMPT.replace( "{today}", datetime.now().strftime("%Y年%m月%d日")))
            text = await client.ask_json(question, prompt)
            return parse_plan(text)
        except (json.JSONDecodeError, ValidationError):
            continue
    return make_fallback(question)


def parse_plan(text: str) -> QuestionPlan:
    """把模型的输出文本解析成 QuestionPlan。
      1. data = json.loads(text)     # 文本不是合法 JSON 时抛 json.JSONDecodeError
      2. return QuestionPlan(**data) # 字段缺失/类型不对时抛 ValidationError
    （这个函数不写 try/except——让异常抛出去，由 plan_question 决定怎么处理）
    """
    data = json.loads(text)
    return QuestionPlan(**data)
