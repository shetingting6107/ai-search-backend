"""数据契约：接口的请求/响应格式定义（Pydantic 模型）。

路由层和服务层都以这里的定义为准——"question 必须是字符串且必填"
这种校验由 Pydantic 自动完成，不用手写 if。
"""

from pydantic import BaseModel


class ChatRequest(BaseModel):
    question: str


class SearchResult(BaseModel):
    """一条搜索结果。D2 练习里手写的那个类在这里正式上岗（D8）。

    注意：这是我们自己的格式，不是 Tavily 的原始返回——clients 层负责
    把外部 API 的字段映射到这里（"防腐层"，D19 换供应商时 agent 层无感）。
    """
    title: str     # 标题
    url: str       # 链接
    snippet: str   # 摘要片段
