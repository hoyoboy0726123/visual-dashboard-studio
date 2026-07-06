"""對話 SSE 路由（對應 SDD §5.2 `POST /api/blocks/{id}/chat`）。

以 Server-Sent Events 串流 agent_service 的 text / chart / error / done 事件。
`get_agent` 依賴注入 AgentService（內含真實 LLMClient）；測試以 fake LLM 覆寫。
"""
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app import schemas
from app.config import settings
from app.database import get_session
from app.repositories import repo
from app.services.agent_service import AgentService
from app.services.llm_client import LLMClient

router = APIRouter(prefix="/api/blocks", tags=["chat"])


def get_agent() -> AgentService:
    """預設使用真實 google-genai LLMClient；測試以 dependency_overrides 覆寫。"""
    return AgentService(LLMClient(api_key=settings.google_api_key, model=settings.llm_model))


def _sse(event: dict) -> str:
    """把事件 dict 序列化為 SSE 訊框。"""
    etype = event.get("type", "message")
    return f"event: {etype}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"


@router.post("/{block_id}/chat")
def chat(
    block_id: str,
    body: schemas.ChatRequest,
    session: Session = Depends(get_session),
    agent: AgentService = Depends(get_agent),
):
    if repo.get_block(session, block_id) is None:
        raise HTTPException(status_code=404, detail="找不到此區塊")

    def event_stream():
        for event in agent.stream_reply(block_id, body.message, session):
            yield _sse(event)

    return StreamingResponse(event_stream(), media_type="text/event-stream")
