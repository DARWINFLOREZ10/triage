from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data.models import Conversation, Message


def get_owned(session: Session, conversation_id: UUID, user_id: UUID) -> Conversation | None:
    conversation = session.get(Conversation, conversation_id)
    if conversation is None or conversation.user_id != user_id:
        return None
    return conversation


def list_for_user(session: Session, user_id: UUID, limit: int) -> list[Conversation]:
    query = (
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.created_at.desc())
        .limit(limit)
    )
    return list(session.scalars(query))


def list_messages(session: Session, conversation_id: UUID, limit: int) -> list[Message]:
    """The most recent ones, in chronological order."""
    query = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc())
        .limit(limit)
    )
    return list(reversed(list(session.scalars(query))))
