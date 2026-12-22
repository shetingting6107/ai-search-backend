"""搜索客户端：封装 Tavily API（D8）。

本层职责：只管"怎么和 Tavily 说话"——认证、请求、把返回映射成我们自己的
SearchResult。不关心搜索结果拿去干嘛（那是 D9 agent 循环的事）。

防腐层设计：search() 的签名里不出现任何 Tavily 的痕迹，
将来换搜索供应商（D19 容错的伏笔）只改本文件，上层零改动。
"""

import os

import httpx
from dotenv import load_dotenv

from app.schemas import SearchResult

load_dotenv()

TAVILY_SEARCH_URL = "https://api.tavily.com/search"


class SearchClient:
    def __init__(self, api_key: str | None = None):
        # api_key 不传则从 .env 读，方便测试
        self.api_key = api_key or os.environ["TAVILY_API_KEY"]

    async def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        """搜索并返回结构化的结果列表。
          1. 构造 headers：Authorization 放 Bearer Token（和 DeepSeek 同款写法）：
               {"Authorization": "Bearer " + self.api_key}
          2. 构造 body 字典（api_key 不放 body，认证走 header）：
               {"query": query, "max_results": max_results}
             文档：https://docs.tavily.com/documentation/api-reference/endpoint/search
          3. 发请求（照抄 LLMClient.ask 的写法，POST + headers + json）：
               async with httpx.AsyncClient(timeout=30) as client:
                   resp = await client.post(TAVILY_SEARCH_URL, headers=headers, json=body)
          3. 状态码不是 200 时 raise RuntimeError(resp.text)
          4. 解析：data = resp.json()
             结果在 data["results"]，每条是 {"title": ..., "url": ..., "content": ...}
             映射成 SearchResult(title=..., url=..., snippet=条目的 content)
          5. 返回 SearchResult 列表（列表推导式一行搞定）

        返回类型 list[SearchResult] 里 list[X] 的写法是 Python 3.9+ 的
        类型标注语法，和 D6 的 dict/list 标注一脉相承。
        """
        headers = {"Authorization": "Bearer " + self.api_key}
        body = {"query": query, "max_results": max_results}
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(TAVILY_SEARCH_URL, headers=headers, json=body)
            if resp.status_code != 200:
                raise RuntimeError(resp.text)
            data = resp.json()
            # results = data["results"] or []
            # output = []
            # if len(results) == 0:
            #     return output
            # for result in results:
            #     output.append(SearchResult(title=result["title"], url=result["url"], snippet=result["content"]))
            # return output
            return [SearchResult(title=r["title"], url=r["url"], snippet=r["content"])
                    for r in data["results"]]


if __name__ == "__main__":
    # 单测：python3 -m app.clients.search（项目根目录，.venv 激活）
    # 预期：打印 5 条真实搜索结果（标题 + URL + 摘要前 80 字）
    import asyncio

    async def _test():
        client = SearchClient()
        results = await client.search("FastAPI 是什么")
        for i, r in enumerate(results, 1):
            print(f"[{i}] {r.title}\n    {r.url}\n    {r.snippet[:80]}...\n")

    asyncio.run(_test())
