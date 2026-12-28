"""D10: 引用合法性校验——防幻觉引用的代码保证。

背景（面试第一问的答案）：大模型可能编造引用——答案里写 [3]，但来源
列表只有 2 条；或者引用编号存在，但那句话的内容和来源 3 毫不相干。
光靠 prompt 要求"不许瞎编"不够，必须在后端做程序校验：

    1. 范围校验：答案里的每个 [n]，n 必须在 1..len(sources) 之间
    2. （进阶）支撑校验：引用 [n] 的那句话，必须和来源 n 的内容有字面重叠

处理策略：校验不通过的引用标记直接从答案中移除（宁可少标，不可错标），
并把问题记进报告，供 D20 的 eval 统计"引用有效率"。
"""

import re

from pydantic import BaseModel

from app.schemas import SearchResult

# 正则：匹配 [数字]。r"\[(\d+)\]" 的含义：
#   \[ 和 \] —— 字面方括号（正则里 [] 有特殊含义，要加反斜杠转义）
#   (\d+)  —— 一位以上数字，括号表示"捕获"这部分，findall 只返回捕获的内容
CITATION_RE = re.compile(r"\[(\d+)\]")


def extract_citations(answer: str) -> list[int]:
    """提取答案中所有引用编号，去重、保持出现顺序。
      1. matches = CITATION_RE.findall(answer)   # 返回 ["1", "2", "7"] 字符串列表
      2. 转成 int，去重保序（回忆 D2 第 5 题 dedup 的思路）
    """
    matches = CITATION_RE.findall(answer)
    return [int(m) for m in dict.fromkeys(matches)]

class CitationIssue(BaseModel):
    """一条引用问题。"""
    citation: int        # 出问题的编号，如 7
    kind: str            # "out_of_range"（越界）或 "unsupported"（无支撑）
    detail: str          # 人可读的说明


class CitationReport(BaseModel):
    """校验报告。"""
    citations: list[int]      # 答案中引用的全部编号（去重后）
    valid: list[int]          # 合法的编号
    invalid: list[int]        # 非法的编号（越界）
    issues: list[CitationIssue]


def validate_citations(answer: str, sources: list[SearchResult]) -> CitationReport:
    """范围校验：答案里的每个 [n] 必须在 1..len(sources) 之间。
      1. citations = extract_citations(answer)
      2. 遍历：1 <= n <= len(sources) 进 valid，否则进 invalid 并记录
         CitationIssue(kind="out_of_range", detail=f"来源只有 {len(sources)} 条，不存在 [{n}]")
      3. 返回 CitationReport
    """
    citations = extract_citations(answer)
    valid = []
    invalid = []
    issues = []
    for citation in citations:
        if 1 <= citation <= len(sources):
            valid.append(citation)
        else:
            invalid.append(citation)
            issues.append(CitationIssue(citation=citation, kind="out_of_range", detail=f"来源只有{len(sources)}条，不存在[{citation}]"))
    return CitationReport(citations=citations, valid=valid, invalid=invalid, issues=issues)


def clean_answer(answer: str, report: CitationReport) -> str:
    """移除非法引用标记，返回干净答案。
    遍历 report.invalid，把答案中的 "[n]"（n 为非法编号）替换成空串。
          提示：str.replace 一次替换一个编号；注意只替换精确的 [7]，
          别把答案里正常的 [70] 里的 "7" 误伤——所以要带方括号整体替换。
    """
    invalids = report.invalid
    if invalids:
        for invalid in invalids:
            answer = answer.replace(f"[{invalid}]", "")
    return answer

# ============ 进阶（选做）：支撑校验 ============
# 思路：把答案按句号/换行切成句子；对含 [n] 的句子，检查它与 sources[n-1]
# 的 snippet 是否有至少 2 个公共词（长度≥2 的词）。没有 → kind="unsupported"。
# 这是简单的字面重叠启发式，工业界用 embedding 相似度（第 3 周学完 RAG
# 你就能升级它）。做完后 validate_citations 里调用它即可。
