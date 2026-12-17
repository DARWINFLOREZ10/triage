from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.data.models import Investigation, InvestigationStatus

ACTIVE = (InvestigationStatus.PENDING, InvestigationStatus.RUNNING)


def get(session: Session, investigation_id: UUID, *, lock: bool = False) -> Investigation | None:
    return session.get(Investigation, investigation_id, with_for_update=lock or None)


def get_active(session: Session, alert_id: UUID) -> Investigation | None:
    query = select(Investigation).where(
        Investigation.alert_id == alert_id, Investigation.status.in_(ACTIVE)
    )
    return session.scalar(query)


def list_for_alert(session: Session, alert_id: UUID, limit: int) -> list[Investigation]:
    query = (
        select(Investigation)
        .where(Investigation.alert_id == alert_id)
        .order_by(Investigation.created_at.desc())
        .limit(limit)
    )
    return list(session.scalars(query))


def count_last_day(session: Session) -> int:
    since = datetime.now(UTC) - timedelta(days=1)
    query = select(func.count()).select_from(Investigation)
    return session.scalar(query.where(Investigation.created_at >= since))
