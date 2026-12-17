from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.data import alert_repository
from app.data.models import Alert, Severity


def receive(
    session: Session,
    *,
    source: str,
    external_id: str,
    title: str,
    description: str,
    severity: Severity,
    service: str,
) -> tuple[Alert, bool]:
    """Returns the alert and whether it is new. A resend from the same source does not duplicate it."""
    existing = alert_repository.get_by_origin(session, source, external_id)
    if existing:
        return existing, False

    alert = Alert(
        source=source,
        external_id=external_id,
        title=title,
        description=description,
        severity=severity,
        service=service,
    )
    session.add(alert)
    try:
        session.commit()
    except IntegrityError:
        # Two simultaneous deliveries of the same alert.
        session.rollback()
        return alert_repository.get_by_origin(session, source, external_id), False
    return alert, True
