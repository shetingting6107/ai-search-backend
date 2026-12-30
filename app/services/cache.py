"""D12: 缓存——相同问题的答案、相同搜索词的结果，24 小时内直接复用。

为什么做缓存（三个理由，面试都能讲）：
    1. 省钱：LLM 按 token 计费，同一个问题问两遍，第二遍是纯浪费
    2. 省额度：Tavily 免费档每月有调用上限，重复搜索词白吃额度
    3. 提速：缓存命中是毫秒级，走 LLM 是秒级

设计取舍（面试官的下一个问题）：
    - 内存 dict：简单快；但重启即失、仅限单实例
    - Redis/数据库：持久、多实例共享；但多一层依赖和运维成本
    本项目选内存 dict + 惰性过期（读取时才检查时间戳，不设后台清理线程），
    并保留 hits/misses 计数——D20 的 eval 报表要用。

缓存键的坑（本项目真实存在）：
    多轮追问时，同一个问题文本配不同 history，答案就该不同。
    → 带 history 的请求必须绕过答案缓存
      （chat_service.py 里会落实这条规则）
"""

import time
from idlelib import query

from app.schemas import SearchResult

TTL_SECONDS = 24 * 3600  # 24 小时，计划书定的硬指标

# 存储结构：{键: (过期时间戳, 值)}——取值时对比时间戳判断是否过期
_answers: dict[str, tuple] = {}
_search_results: dict[str, tuple] = {}

# 命中/未命中计数（模块级全局状态，D20 出报表用）
_hits = 0
_misses = 0


def _now() -> float:
    """当前时间戳。单独抽成函数是为了让测试能"伪造时间"
    （测试里 cache._now = lambda: 未来时刻，就能验证过期逻辑）。"""
    return time.time()


def _normalize(text: str) -> str:
    """缓存键规范化：同一个问题的不同写法应该命中同一条缓存。
    至少处理首尾空白和大小写（"  FastAPI 是什么 " 和 "fastapi 是什么"
    算同一个问题吗？——规范化的目标就是让它算）
    """
    return text.strip().title()


def get_answer(question: str) -> str | None:
    """命中 → 返回值；未命中或已过期 → 返回 None，并记一笔 hits/misses。
      1. 取 _answers[_normalize(question)]，不存在 → _misses += 1，return None
      2. 对比过期时间戳和 _now()：过期 → 顺手删掉这条（惰性清理）、
         _misses += 1、return None
      3. 没过期 → _hits += 1，返回值
    （解包元组用什么语法？D11 刚用过）
    """
    global _misses,_hits
    key = _normalize(question)
    tup = _answers.get(key)
    if tup is None :
        # 未匹配
        _misses += 1
        return None
    expires = tup[0]
    ans = tup[1]
    if _now() > expires:
        # 已过期
        _misses += 1
        del _answers[key]
        return None
    _hits += 1
    return ans



def set_answer(question: str, answer: str):
    """写入答案缓存。过期时间戳 = _now() + TTL_SECONDS。"""
    tup = _now() + TTL_SECONDS, answer
    _answers[_normalize(question)] = tup


def get_search_results(query: str) -> list[SearchResult] | None:
    """搜索缓存版，逻辑和 get_answer 同构。"""
    global _misses,_hits
    key = _normalize(query)
    tup = _search_results.get(key)
    if tup is None :
        _misses += 1
        return None
    expires = tup[0]
    ans = tup[1]
    if _now() > expires:
        _misses += 1
        del _search_results[key]
        return None
    _hits += 1
    return ans


def set_search_results(query: str, results: list[SearchResult]):
    """搜索结果缓存版，逻辑和 set_answer 同构。"""
    tup = _now() + TTL_SECONDS, results
    _search_results[_normalize(query)] = tup


def stats() -> dict:
    """返回缓存统计，D20 用。当前 {"hits": n, "misses": n} 即可。"""
    return {"hits": _hits, "misses": _misses}


class CachedSearchClient:
    """给 SearchClient 套一层缓存的包装器（透明代理）。

    用法：agent 里调的 search.search(...) 不关心对象是谁，
    只要有同名方法、同签名就能用——这叫"鸭子类型"
    （D2 的面向对象知识点：不看类型，看行为）。

    效果：agent.py 一行不改，搜索就获得了缓存能力。
    """

    def __init__(self, inner):
        self._inner = inner

    async def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        """
          1. cached = get_search_results(query)，非 None → 直接 return
          2. 未命中 → results = await self._inner.search(query, max_results)，
             set_search_results 存一份，再 return
        """
        cached = get_search_results(query)
        if cached:
            return cached
        result = await self._inner.search(query, max_results)
        set_search_results(query, result)
        return result




def clear():
    """清空两层缓存并重置计数（D13 评测用）。

    为什么评测前要清：D12 的缓存会让重复问题零调用——
    但评测的目的恰恰是"每次都真实调用、看真实表现"，
    不清缓存，重跑过的题都测了个寂寞。
    """
    #清空 _answers、_search_results，重置 _hits/_misses
    global _hits, _misses
    _answers.clear()
    _search_results.clear()
    _hits, _misses = 0, 0
