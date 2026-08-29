"""Chat routes. No `from __future__ import annotations` here — see the note
at the top of routes/projects.py: slowapi's rate-limit decorator breaks
FastAPI's dependency injection when annotations are strings."""
from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.api.deps import DbSession, get_owned_project
from app.config import get_settings
from app.core.rate_limit import limiter
from app.db.models import ChatMessage, ResearchProject
from app.schemas.chat import ChatHistoryItem, ChatMessageRequest, ChatMessageResponse
from app.services.chat_service import handle_chat_message

router = APIRouter(prefix="/projects/{project_id}/chat", tags=["chat"])
settings = get_settings()


@router.get("", response_model=list[ChatHistoryItem])
async def get_chat_history(db: DbSession, project: ResearchProject = Depends(get_owned_project)) -> list[ChatHistoryItem]:
    result = await db.execute(
        select(ChatMessage).where(ChatMessage.project_id == project.id).order_by(ChatMessage.created_at.asc())
    )
    return [ChatHistoryItem.model_validate(m) for m in result.scalars().all()]


@router.post("", response_model=ChatMessageResponse)
@limiter.limit(f"{settings.rate_limit_chat_per_minute}/minute")
async def post_chat_message(
    request: Request,
    payload: ChatMessageRequest,
    db: DbSession,
    project: ResearchProject = Depends(get_owned_project),
) -> ChatMessageResponse:
    result = await handle_chat_message(db, project, payload.message)
    return ChatMessageResponse(reply=result.reply, report_updated=result.report_updated)
