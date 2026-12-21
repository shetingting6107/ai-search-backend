"""搜索客户端（D8 开工时实现）。

设计预告——接口会对齐 D2 写过的 SearchResult 类：

    class SearchClient:
        async def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
            \"\"\"返回搜索结果列表，每条含 标题/摘要/URL。\"\"\"

D9 的 agent 循环将调用：plan_question() 决定搜索词 → SearchClient.search()
执行搜索 → 结果回塞给模型。计划用 Tavily 免费档。
"""
