from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data.models import User


def get_by_id(session: Session, user_id: UUID) -> User | None:
    return session.get(User, user_id)


def get_by_email(session: Session, email: str) -> User | None:
    return session.scalar(select(User).where(User.email == email))
