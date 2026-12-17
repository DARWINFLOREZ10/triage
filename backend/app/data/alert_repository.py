from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data.models import Alert


def get(session: Session, alert_id: UUID) -> Alert | None:
    return session.get(Alert, alert_id)


def get_by_origin(session: Session, source: str, external_id: str) -> Alert | None:
    query = select(Alert).where(Alert.source == source, Alert.external_id == external_id)
    return session.scalar(query)


def list_recent(session: Session, limit: int, offset: int) -> list[Alert]:
    query = select(Alert).order_by(Alert.created_at.desc()).limit(limit).offset(offset)
    return list(session.scalars(query))


def list_for_service(session: Session, service: str, limit: int) -> list[Alert]:
    query = (
        select(Alert).where(Alert.service == service).order_by(Alert.created_at.desc()).limit(limit)
    )
    return list(session.scalars(query))
