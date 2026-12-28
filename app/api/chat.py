"""路由层：/chat 相关的 HTTP 接口。

本层规则：只做"收请求 → 调 service → 包装响应"三件事。
不在这里写任何业务逻辑（不算账、不重试、不碰 LLM），
这样 HTTP 细节和业务逻辑互不干扰，两边都能单独改。
"""

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.schemas import ChatRequest
from app.services import chat_service

router = APIRouter()


@router.post("/chat")
async def chat(req: ChatRequest):
    #(D11)：把 req.history 一并传给 service（首轮为空列表，向后兼容）
    answer = await chat_service.answer_question(req.question, req.history)
    return {"answer": answer}


@router.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    return StreamingResponse(
        chat_service.stream_answer(req.question),
        media_type="text/event-stream",
    )
