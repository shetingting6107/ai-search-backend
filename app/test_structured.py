"""D6 验收脚本：测结构化输出的解析失败率。

运行（在 app/ 目录、.venv 激活状态下）：
    python3 test_structured.py

验收标准：100 次调用，解析失败率 < 5%（重试后仍失败算一次失败）。
deepseek-flash 很便宜，100 次大约花费几分钱，放心跑。
"""

import asyncio
import os

from dotenv import load_dotenv

from app.clients.llm import LLMClient
from app.services.planner import make_fallback, plan_question

load_dotenv()

# 日常问题测试集——D13 会扩建成正式 eval 集，这里先用 20 条跑 5 轮 = 100 次
QUESTIONS = [
    "今天北京天气怎么样",
    "Python 的列表和元组有什么区别",
    "什么是 FastAPI",
    "帮我写一首关于秋天的短诗",
    "最近有什么热门 AI 新闻",
    "1 加 1 等于几",
    "怎么在家做红烧肉",
    "什么是量子计算",
    "2026 年世界杯在哪里举办",
    "推荐几本学习 Python 的书",
    "如何快速入睡",
    "什么是 RAG 检索增强生成",
    "明天适合洗车吗",
    "解释一下递归",
    "现在美元对人民币汇率多少",
    "怎么给手机省流量",
    "什么是光合作用",
    "本周有什么新上映的电影",
    "如何学习 SQL",
    "猫一般能活多久",
]


async def main():
    client = LLMClient(api_key=os.environ["DEEPSEEK_API_KEY"])

    total = 0
    failed = 0   # 重试后仍失败（走了降级）的次数

    for round_no in range(5):
        for q in QUESTIONS:
            total += 1
            plan = await plan_question(client, q)
            if plan.model_dump() == make_fallback(q).model_dump():
                failed += 1
                print(f"解析失败：{q}")
            # 判断 plan 是不是降级方案（如何比较两个 QuestionPlan 是否相等？
            #       提示：QuestionPlan 是 BaseModel，它有个方法能转成字典）
            #       如果是 → failed += 1，并 print 出问题的问题文本
        print(f"进度: {total}/100")

    print(f"\n总计 {total} 次调用，解析失败 {failed} 次，失败率 {failed/total*100:.1f}%")
    print("验收标准: < 5%")


if __name__ == "__main__":
    asyncio.run(main())
