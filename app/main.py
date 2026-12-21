"""FastAPI 入口：AI 搜索助手后端。

D4 目标：/chat 接口打通完整链路（收问题 → 调 LLM → 返回答案）。

启动方式（在 app/ 目录下执行）：
    uvicorn main:app --reload

验收方式（另开一个终端）：
    curl -X POST http://localhost:8000/chat \
         -H "Content-Type: application/json" \
         -d '{"question": "用一句话解释什么是 Python"}'

预期：curl 打印出 {"answer": "..."}，answer 是 DeepSeek 的真实回答。

启动后还可以在浏览器打开 http://localhost:8000/docs 看自动生成的接口文档
——这就是 FastAPI 宣传的 "自动文档"，面试可以提。
"""

import os
import time

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from database import init_db, log_call
from llm import LLMClient

load_dotenv()  # 把项目根目录 .env 里的变量加载进 os.environ

app = FastAPI(title="AI 搜索助手")

init_db()  # 启动时建表（D5 新增）

# 从环境变量读 key（标准库 os 模块，os.environ["DEEPSEEK_API_KEY"]），
# 然后创建客户端：client = LLMClient(api_key=...)
client = LLMClient(api_key=os.environ.get("DEEPSEEK_API_KEY"))


# Pydantic 模型：定义请求体长什么样，FastAPI 自动做校验
# （"question 必须是字符串且必填"这种检查就不用你手写 if 了）
class ChatRequest(BaseModel):
    question: str


@app.post("/chat")
async def chat(req: ChatRequest):
    """对话接口：收问题，返回答案。
      1. answer = await client.ask(req.question)
      2. 返回 {"answer": answer}
    """
    answer = await client.ask(req.question)
    return {"answer": answer}


@app.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    """流式对话接口（D5 验收）：答案逐字返回，调用完自动落库。

    验收方式（注意 -N 参数：禁止 curl 缓冲，否则看不到逐字效果）：
        curl -N -X POST http://localhost:8000/chat/stream \
             -H "Content-Type: application/json" \
             -d '{"question": "用三句话介绍 FastAPI"}'

    SSE 数据格式：每一段前面加 "data: "，段与段之间空一行（\\n\\n）。
    """
    start = time.time()
    stats = {}   # stream_ask 会把 token 用量填进这里

    async def gen():
        async for text in client.stream_ask(req.question, stats):
            yield f"data: {text}\n\n"
        duration_ms = int((time.time() - start) * 1000)
        log_call(req.question, duration_ms, stats.get("prompt_tokens", 0), stats.get("completion_tokens", 0))
    return StreamingResponse(gen(), media_type="text/event-stream")
