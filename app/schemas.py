"""数据契约：接口的请求/响应格式定义（Pydantic 模型）。

路由层和服务层都以这里的定义为准——"question 必须是字符串且必填"
这种校验由 Pydantic 自动完成，不用手写 if。
"""

from pydantic import BaseModel


class ChatRequest(BaseModel):
    question: str
