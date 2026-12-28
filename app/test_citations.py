"""D10 单测：引用校验（纯函数，不需要网络，不需要 LLM）。

运行（项目根目录，.venv 激活）：
    python3 -m app.test_citations
"""

from app.schemas import SearchResult
from app.services.citations import (
    clean_answer,
    extract_citations,
    validate_citations,
)

SOURCES = [
    SearchResult(title="FastAPI 指南", url="http://a.com", snippet="FastAPI 是一个现代 Web 框架"),
    SearchResult(title="Flask 入门", url="http://b.com", snippet="Flask 是轻量级 Python 框架"),
    SearchResult(title="Django 文档", url="http://c.com", snippet="Django 是全栈框架"),
]


def check(name: str, got, want) -> bool:
    ok = got == want
    print(f"{'✓' if ok else '✗'} {name}: got={got!r} want={want!r}")
    return ok


def main():
    all_ok = True

    # 1. 提取：去重、保序、忽略非数字
    all_ok &= check("提取 [1][2][1][x]",
                    extract_citations("见[1]和[2]，又说[1]，还有[x][10]"),
                    [1, 2, 10])

    # 2. 校验：越界检测
    report = validate_citations("结论A[1]，结论B[7]，结论C[3]", SOURCES)
    all_ok &= check("valid", sorted(report.valid), [1, 3])
    all_ok &= check("invalid", report.invalid, [7])
    all_ok &= check("issues 数量", len(report.issues), 1)
    all_ok &= check("issue.kind", report.issues[0].kind, "out_of_range")

    # 3. 清洗：越界标记被移除，合法的保留
    cleaned = clean_answer("结论A[1]，结论B[7]已被移除", report)
    all_ok &= check("清洗", cleaned, "结论A[1]，结论B已被移除")

    print("\n全部通过" if all_ok else "\n有失败项，逐个对照修")


if __name__ == "__main__":
    main()
