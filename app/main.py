"""入口：只负责组装。

创建 app → 初始化数据库 → 挂路由。不包含任何业务逻辑——逻辑都在各层里。
分层见 app/__init__.py 的说明。

启动方式（注意：从项目根目录运行，命令从 main:app 变成了 app.main:app）：
    uvicorn app.main:app --reload
"""

import os

from dotenv import load_dotenv
from fastapi import FastAPI

from app.api.chat import router as chat_router
from app.database import init_db

load_dotenv()

app = FastAPI(title="AI 搜索助手")
init_db()

app.include_router(chat_router)


@app.get("/health")
def health():
    """探活接口：检查服务是否正常运行，返回 {"status": "ok"}。"""
    return {"status": "ok"}
