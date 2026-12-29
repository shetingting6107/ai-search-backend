"""D12 验收：答案缓存 + 搜索结果缓存（24h TTL）。

运行：source .venv/bin/activate && python3 -m app.test_cache
单测全部用假时钟 / 假客户端，不花一分钱；
__main__ 的真实链路测试会实际调用一次 API（第二次命中缓存免费）。
"""

import asyncio

from app.schemas import SearchResult
from app.services import cache


def test_normalize():
    assert cache._normalize("  FastAPI 是什么 ") == cache._normalize("fastapi 是什么")
    print("✓ 键规范化：大小写、首尾空白不影响命中")


def test_answer_roundtrip_and_expiry():
    cache._answers.clear()
    cache._hits = 0
    cache._misses = 0

    cache.set_answer("Python 是谁发明的", "Guido van Rossum")
    assert cache.get_answer("Python 是谁发明的") == "Guido van Rossum"
    assert cache._hits == 1

    # 未命中计数
    assert cache.get_answer("完全没问过的问题") is None
    assert cache._misses == 1

    # 伪造时间跳到 24 小时之后：必须过期
    real_now = cache._now
    cache._now = lambda: real_now() + cache.TTL_SECONDS + 1
    try:
        assert cache.get_answer("Python 是谁发明的") is None
        assert "Python 是谁发明的" not in cache._answers, "过期条目应被惰性清理"
        assert cache._misses == 2
    finally:
        cache._now = real_now  # 无论断言成败都恢复，别污染后续测试
    print("✓ 答案缓存：存取、命中/未命中计数、过期清理都正确")


class FakeSearch:
    """假搜索：数被调了几次，返回固定结果。"""

    def __init__(self):
        self.call_count = 0

    async def search(self, query: str, max_results: int = 5):
        self.call_count += 1
        return [SearchResult(title=f"{query}的结果", url=f"https://x.com/{self.call_count}", snippet="...")]


def test_cached_search_wrapper():
    cache._search_results.clear()
    inner = FakeSearch()
    wrapped = cache.CachedSearchClient(inner)

    r1 = asyncio.run(wrapped.search("FastAPI"))
    r2 = asyncio.run(wrapped.search("FastAPI"))
    assert inner.call_count == 1, f"相同搜索词第二次不该再调真客户端，实际调了 {inner.call_count} 次"
    assert r1 == r2, "缓存返回的结果应与首次一致"
    assert r1[0].title == "FastAPI的结果"
    print("✓ 搜索缓存：包装器透明生效，重复查询零外部调用")


def test_stats():
    cache._answers.clear()
    cache._search_results.clear()
    cache._hits = 0
    cache._misses = 0
    cache.set_answer("q", "a")
    cache.get_answer("q")
    cache.get_answer("nope")
    s = cache.stats()
    assert s == {"hits": 1, "misses": 1}, f"stats 不对: {s}"
    print("✓ stats 计数正确")


if __name__ == "__main__":
    # test_normalize()
    # test_answer_roundtrip_and_expiry()
    # test_cached_search_wrapper()
    # test_stats()
    #
    # 真实链路：同一个问题问两遍，第二遍应命中缓存（秒回、零 LLM 调用）
    import os
    import time

    from dotenv import load_dotenv

    load_dotenv()
    from app.services import chat_service

    async def live():
        print("\n=== 真实链路：重复问题缓存 ===")
        q = "缓存测试：1加1等于几？"
        t1 = time.time()
        a1 = await chat_service.answer_question(q)
        print(f"[第1次] {time.time() - t1:.1f}s  答案: {a1[:50]}")
        t2 = time.time()
        a2 = await chat_service.answer_question(q)
        print(f"[第2次] {time.time() - t2:.1f}s  答案: {a2[:50]}")
        assert a1 == a2, "缓存命中时两次答案应完全一致"
        print(f"缓存统计: {cache.stats()}")

    asyncio.run(live())
