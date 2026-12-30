"""D13：评测脚本——20 条日常问题逐条过 agent，落一张 CSV 成绩表。

运行：source .venv/bin/activate && python3 -m app.run_eval
产出：eval/results/result_<时间戳>.csv

CSV 列：id, question, category, expect_search, actual_search, search_match,
        search_queries, duration_s, answer_chars, citation_count, useful, note
其中 useful（答案有用性）脚本判不了，留空给人工填——
填完这张表就是周末验收的依据，也是简历里"20 条 eval"的数据来源。

注意：本脚本会真实消耗 DeepSeek token 和 Tavily 额度（约 20 次完整 agent 流程），
跑之前确认 .env 里的 key 有效。
"""

import csv
import json
import time
from datetime import datetime
from pathlib import Path

from app.services import cache, chat_service
from app.services.citations import extract_citations

QUESTIONS_PATH = Path(__file__).resolve().parent.parent / "eval" / "questions.json"
RESULTS_DIR = Path(__file__).resolve().parent.parent / "eval" / "results"


async def run_one(item: dict) -> dict:
    """跑一道题，返回一行成绩。
    (D13)：
      1. 每题开跑前 cache.clear()——缓存会让评测测了个寂寞
      2. metrics = {} 传给 chat_service.answer_question(question, metrics=metrics)
      3. 计时：time.time() 前后差值
      4. actual_search 从 metrics 里读（metrics.get("searched", False)），
         search_queries 用 " / ".join 拼成一格
      5. citation_count = len(extract_citations(answer))
         ——D10 的引用提取在这里复用，出厂前校验过的答案里剩下的都是合法的
      6. 组装成 dict 返回，键和 CSV 列名一致；
         useful 留空字符串，note 带原题的备注
      7. 单题失败（异常）不能拖垮整场评测：try/except 包住，
         失败行的 duration_s 记 -1、answer 记出错原因
    """
    result = {}
    cache.clear()
    metrics = {}
    start = time.time()
    try:
        ans = await chat_service.answer_question(question=item["question"], metrics=metrics)
        cost = time.time() - start
        actual_search = metrics.get("searched", False)
        search_queries = "/".join(metrics.get("queries", []))
        citation_count = len(extract_citations(ans))
        result["id"] = item["id"]
        result["question"] = item["question"]
        result["category"] = item["category"]
        result["expect_search"] = item["expect_search"]
        result["actual_search"] = actual_search
        result["search_match"] = actual_search == item["expect_search"]
        result["search_queries"] = search_queries
        result["duration_s"] = cost
        result["answer_chars"] = len(ans)
        result["citation_count"] = citation_count
        result["useful"] = ""
        result["note"] = item["note"]
    except Exception as e:
        actual_search = metrics.get("searched", False)
        result["id"] = item["id"]
        result["question"] = item["question"]
        result["category"] = item["category"]
        result["expect_search"] = item["expect_search"]
        result["actual_search"] = actual_search
        result["search_match"] = False
        result["search_queries"] = "/".join(metrics.get("queries", []))
        result["duration_s"] = -1
        result["answer_chars"] = -1
        result["citation_count"] = 0
        result["useful"] = ""
        result["note"] = f"ERROR:{type(e).__name__}: {e}"
    return result


async def main():
    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    rows = []
    for item in questions:
        row = await run_one(item)
        rows.append(row)
        # 每跑完一题存一次盘：跑到一半挂了也有 partial 成绩
        # （20 题要几分钟，别等全跑完才写文件）
        print(f"[{row['id']}/20] {row['question'][:20]}... "
              f"搜索={row['actual_search']} 耗时={row['duration_s']}s")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / f"result_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # 汇总：周末验收的三条硬指标从这里算
    ok_rows = [r for r in rows if r["duration_s"] >= 0]
    avg_dur = sum(r["duration_s"] for r in ok_rows) / len(ok_rows)
    mismatches = [r for r in ok_rows
                  if r["actual_search"] != r["expect_search"]]
    no_citation_when_searched = [
        r for r in ok_rows
        if r["actual_search"] and r["citation_count"] == 0
    ]
    print(f"\n成绩表: {out}")
    print(f"平均耗时: {avg_dur:.1f}s（验收线 <15s）")
    print(f"搜索判断与预期不符: {len(mismatches)} 题")
    for r in mismatches:
        print(f"  - [{r['id']}] {r['question']}（预期搜索={r['expect_search']} 实际={r['actual_search']}）")
    print(f"搜了却没给引用: {len(no_citation_when_searched)} 题")
    print("有用性列请人工填完后统计 ≥80% 达标线")


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
