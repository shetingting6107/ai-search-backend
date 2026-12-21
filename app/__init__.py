"""app 包：AI 搜索助手后端。

分层结构（D7 整理，面试高频考点）：
    api/        路由层：只关心 HTTP——收什么请求、返回什么响应
    services/   业务层：接口背后的逻辑——编排客户端、落库、重试降级
    clients/    客户端层：和外部世界通信——LLM API、搜索 API
    schemas.py  数据契约：请求/响应的格式定义
    database.py 数据层：SQLite 存取
"""
