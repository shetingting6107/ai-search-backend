"""D9: 手写 agent 循环——本项目的大脑（32 天核心，面试重中之重）。

循环结构（规划 → 执行 → 反思）：
    用户问题
      →【规划】planner 决定：要不要搜？搜什么？（D6 的 plan_question）
      →【执行】SearchClient 搜索，结果收集进 sources（D8）
      →【反思】模型判断：资料够不够回答？
           够   →【生成】基于资料写带引用 [n] 的答案，收工
           不够 → 模型给出新搜索词，回到【执行】再来一轮
      → 最多 MAX_ROUNDS 轮，耗尽后降级：基于已有资料强行作答

为什么手写、不用 LangChain/LangGraph（面试必问）：
    手写循环每一步都可解释、可单测、可日志；出了问题能在白板上推导。
    框架的循环是黑盒，调 prompt 时不知道框架在干什么。

防死循环：无论模型多想"再搜一次"，MAX_ROUNDS 是硬上限。
"""

import json

from pydantic import BaseModel, ValidationError

from app.clients.llm import LLMClient
from app.clients.search import SearchClient
from app.schemas import SearchResult
from app.services import memory
from app.services.citations import clean_answer, validate_citations
from app.services.planner import plan_question
from datetime import datetime

MAX_ROUNDS = 3  # 硬上限：agent 最多搜索 3 轮

CHECK_PROMPT = """你是资料充分性检查员。今天是{today},涉及"本周/最近"等相对时间时按此换算。判断已有搜索结果是否足以回答用户问题。

严格只输出 JSON（不要任何其他文字）：
{"sufficient": true或false, "reason": "一句话说明"}

已有的搜索结果：
{sources}

用户问题：{question}

"""

ANSWER_PROMPT = """你是严谨的回答助手。今天是{today},涉及"本周/最近"等相对时间时按此换算。基于【给定资料】回答用户问题。

硬性要求：
1. 只能使用资料中的信息，资料没有的就明说"资料未提及"，禁止编造
2. 每个关键结论后用 [n] 标注来源（编号对应资料前的编号）
3. 用中文、条理清晰地回答

【给定资料】
{sources}

【用户问题】
{question}
"""

NEW_QUERY_PROMPT = """已有搜索结果不足以回答用户问题。今天是{today},涉及"本周/最近"等相对时间时按此换算。分析还缺什么信息，给出一个新的搜索词。

严格只输出 JSON：{"new_query": "新的搜索词"}

已有的搜索结果：
{sources}

用户问题：{question}
"""

NOT_ANSWERABLE = "资料不足，无法完整回答。"


class SufficiencyCheck(BaseModel):
    """反思步骤的决策结果。"""
    sufficient: bool
    reason: str


class AgentAnswer(BaseModel):
    """agent 的最终产出。"""
    answer: str
    sources: list[SearchResult]


def format_sources(sources: list[SearchResult]) -> str:
    """把搜索结果格式化成带编号的文本，供塞进 prompt：
        [1] 标题
        URL: ...
        摘要: ...
    用 enumerate(sources, 1) 拼接，每段之间空一行
    """
    part = []
    for i, source in enumerate(sources, 1):
        part.append(f"[{i} 标题：{source.title}\nURL: {source.url}\n摘要：{source.snippet}]")
    return "\n\n".join(part)


async def check_sufficiency(llm: LLMClient, question: str,
                            sources: list[SearchResult]) -> SufficiencyCheck:
    """反思：资料够不够？（D6 结构化输出的同款套路）
      1. text = await llm.ask_json(question 占位后的 CHECK_PROMPT, system="")——
         注意 CHECK_PROMPT 里有 {sources} 和 {question} 两个占位，用 str.format 或
         f-string 提前填好再传入（想想 ask_json 的第二个参数是干嘛的）
      2. data = json.loads(text)
      3. return SufficiencyCheck(**data)
      4. 解析失败时降级为 sufficient=True（宁可基于不充分资料作答，
         也不要陷入无限搜索）——用 try/except 包住 2-3 步
    """
    today = datetime.now().strftime("%Y年%m月%d日")
    prompt = (CHECK_PROMPT.replace("{sources}", format_sources(sources)).replace("{question}", question).replace("{today}", today))
    text = await llm.ask_json(prompt, system="")
    try:
        return SufficiencyCheck(**json.loads(text))
    except (json.decoder.JSONDecodeError, ValidationError, KeyError) as e:
        print(f"反思解析失败，模型原始输出: {repr(text)}")  # repr 显示隐藏字符
        return SufficiencyCheck(sufficient=True, reason="解析失败，默认资料足够")


async def finalize_answer(answer: str, sources: list[SearchResult]) -> str:
    """D10：答案出厂前的引用校验与清洗。
      1. report = validate_citations(answer, sources)
      2. 如果 report.invalid 非空：打印警告（问题文本 + 非法编号），
         D20 会统计这个指标
      3. return clean_answer(answer, report)
    """
    report = validate_citations(answer, sources)
    if report.invalid:
        #说明存在非法数据，要打印出来
        print(f"[引用校验] 非法引用 {report.invalid}，来源共 {len(sources)} 条，已移除")
    return clean_answer(answer, report)




async def run_agent(llm: LLMClient, search: SearchClient,
                    question: str,
                    history: list | None = None,
                    metrics: dict | None = None) -> AgentAnswer:
    """agent 主循环。
      0. D11 新增：如果带历史（多轮追问），先用 memory.build_user_prompt
         把"摘要 + 最近轮次 + 当前问题"拼成一个完整用户消息，
         之后本函数里所有原本用 question 的地方
         （planner / check_sufficiency / ANSWER_PROMPT）
         都改用拼好的这个消息；日志里仍打印原始 question
      1. plan = await plan_question(llm, question)
      2. sources = [] 收集所有轮次的搜索结果
      3. for round_no in range(1, MAX_ROUNDS + 1):
           a. 如果 plan.need_search 且 plan.search_query 非空：
              results = await search.search(plan.search_query)
              去重后并入 sources（去重提示：按 url 去重，
              回忆 D2 第 5 题 dedup 的思路——这里要先想到怎么按字段去重）
           b. check = await check_sufficiency(llm, question, sources)
           c. 如果 check.sufficient：
              answer = await llm.ask(填好占位的 ANSWER_PROMPT)
              return AgentAnswer(answer=answer, sources=sources)
           d. 不够 → 让模型给出下一轮搜索词：
              再调一次 ask_json，让模型输出
              {"new_query": "..."}，解析出来赋给 plan.search_query，继续循环
              （解析失败就 break，跳出循环走下面的降级）
      4. 循环耗尽（3 轮都没说 sufficient）：降级——直接用已有 sources 生成答案
      5. 打印每轮日志：第几轮、搜了什么、收集到几条（print 即可，
         D20 会把日志规范进数据库）
    """
    today = datetime.now().strftime("%Y年%m月%d日")
    # (D11)：history 非空时，用 memory.build_user_prompt 拼出
    # 带上下文的完整问题；为空时 zero 开销，直接用原始 question。
    if history:
        question = await memory.build_user_prompt(llm, question, history)
    plan = await plan_question(llm, question)
    sources = []
    # 经判断，不需要搜索资料，直接输出结果
    if not plan.need_search:
        #(D13)：metrics 非空时记录 {"searched": False}
        if metrics is not None:
            metrics["searched"] = False
        answer = await llm.ask(question)
        # (D14)：eval 发现直答分支没走 finalize_answer，
        # 答案里的 nums[1] 这类代码下标被引用正则误捕（Q4 citation_count=1）。
        # 直答分支的 sources 是空列表——finalize_answer 会把所有 [n] 判为越界清掉，
        # 正好符合"没搜索的答案不该有引用"的语义，一行改动。
        return AgentAnswer(answer=await finalize_answer(answer, []), sources=[])
    for round_no in range(1, MAX_ROUNDS + 1):
        print(f"当前是第{round_no}轮搜索")
        if plan.need_search and plan.search_query:
            # (D13)：metrics 非空时记录 {"searched": True}，
            # 并把本轮搜索词追加进 metrics["queries"] 列表
            if metrics is not None:
                metrics["searched"] = True
                metrics.setdefault("queries",[]).append(plan.search_query)
            results = await search.search(plan.search_query)
            by_url = {s.url: s for s in sources + results}
            sources = list(by_url.values())
            print(f"搜索到了{len(sources)}条")
        if sources:
            check = await check_sufficiency(llm, question, sources)
        else:
            check = SufficiencyCheck(sufficient=False,reason="无资料，无需搜索")
        if check.sufficient:
            prompt = ANSWER_PROMPT.format(sources=format_sources(sources), question=question, today=today)
            answer = await llm.ask(prompt)
            # D10：出厂前校验并清洗引用
            return AgentAnswer(answer=await finalize_answer(answer, sources), sources=sources)
        try:
            text = await llm.ask_json(NEW_QUERY_PROMPT.format(sources=format_sources(sources), question=question, today=today), system="")
            plan.search_query = json.loads(text)["new_query"]
        except (json.decoder.JSONDecodeError, ValidationError,KeyError):
            break
    #在处理过程中break或循环次数用尽也没有找到：降级
    answer = await llm.ask(ANSWER_PROMPT.format(sources=format_sources(sources), question=question, today=today))
    # D10：降级答案同样要过引用校验
    return AgentAnswer(answer=await finalize_answer(answer, sources), sources=sources)
