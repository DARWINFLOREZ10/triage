import json
from collections.abc import Iterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse

from app.api.dependencies import CurrentUser, DbDep, SettingsDep
from app.api.schemas import ConversationOut, MessageOut, Question
from app.core.rate_limit import AttemptLimiter
from app.data import conversation_repository
from app.data.models import Role
from app.llm.provider import PermanentLLMError
from app.services import chat_service

router = APIRouter(prefix="/conversations", tags=["conversations"])
PageSize = Annotated[int, Query(ge=1, le=100)]


def limit_questions(request: Request, user: CurrentUser, settings: SettingsDep) -> None:
    limiter = AttemptLimiter(request.app.state.redis, settings.chat_questions_per_minute, 60)
    if not limiter.allow(f"chat:{user.id}"):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Too many questions. Wait a minute."
        )
    if user.role == Role.GUEST:
        # Shared cap so the demo cannot use up the quota.
        daily = AttemptLimiter(request.app.state.redis, settings.guest_questions_per_day, 86400)
        if not daily.allow("chat:guests"):
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS, "The demo reached its limit for today."
            )


def to_server_sent_events(events: Iterator[tuple[str, dict]]) -> Iterator[str]:
    for name, data in events:
        yield f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/ask", dependencies=[Depends(limit_questions)])
def ask(
    data: Question, request: Request, user: CurrentUser, db: DbDep, settings: SettingsDep
):
    """Streams the answer (Server-Sent Events) with the sources at the end."""
    try:
        provider = request.app.state.create_provider()
    except PermanentLLMError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "The AI is not configured")
    try:
        turn = chat_service.start_turn(db, user.id, data.question, data.conversation_id)
    except chat_service.ConversationNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found")

    events = chat_service.answer(
        request.app.state.session_factory, provider, turn, settings.search_limit
    )
    return StreamingResponse(
        to_server_sent_events(events),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("", response_model=list[ConversationOut])
def list_conversations(user: CurrentUser, db: DbDep, limit: PageSize = 50):
    return conversation_repository.list_for_user(db, user.id, limit)


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
def list_messages(conversation_id: UUID, user: CurrentUser, db: DbDep, limit: PageSize = 100):
    if conversation_repository.get_owned(db, conversation_id, user.id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found")
    return conversation_repository.list_messages(db, conversation_id, limit)
