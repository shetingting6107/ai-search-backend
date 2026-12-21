"""业务层：接口背后的逻辑。

chat_service.py —— 对话业务：调 LLM、组织流式响应、记录日志
planner.py      —— 搜索规划：结构化输出 + 重试降级（D6，从 structured.py 迁入）
"""
