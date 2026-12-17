from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.agent.catalog import ADMIN_ONLY, Action
from app.data import alert_repository, investigation_repository
from app.data.models import Investigation, InvestigationStatus, Role, User
from app.demo.scenarios import DEMO_SOURCE
from app.services.expiry import expire_if_old
from app.services.investigation_service import Enqueue


class NotFound(Exception):
    pass


class NotAllowed(Exception):
    pass


class NotPending(Exception):
    pass


class ProposalExpired(Exception):
    pass


def approve(
    session: Session,
    investigation_id: UUID,
    user: User,
    note: str,
    enqueue: Enqueue,
    ttl_minutes: int,
) -> Investigation:
    investigation = _lock(session, investigation_id)
    _check_permission(session, investigation, user)
    # Repetir una aprobación solo vuelve a encolar; la ejecución no se duplica.
    if investigation.status != InvestigationStatus.APPROVED:
        _require_pending(session, investigation, ttl_minutes)
        _record(investigation, InvestigationStatus.APPROVED, user, note)
    session.commit()
    enqueue(investigation.id)
    return investigation


def reject(
    session: Session, investigation_id: UUID, user: User, note: str, ttl_minutes: int
) -> Investigation:
    investigation = _lock(session, investigation_id)
    _check_permission(session, investigation, user)
    _require_pending(session, investigation, ttl_minutes)
    _record(investigation, InvestigationStatus.REJECTED, user, note)
    session.commit()
    return investigation


def _lock(session: Session, investigation_id: UUID) -> Investigation:
    # El bloqueo hace que dos decisiones simultáneas se atiendan una tras otra.
    investigation = investigation_repository.get(session, investigation_id, lock=True)
    if investigation is None:
        raise NotFound
    return investigation


def _check_permission(session: Session, investigation: Investigation, user: User) -> None:
    if user.role == Role.GUEST:
        alert = alert_repository.get(session, investigation.alert_id)
        if alert.source != DEMO_SOURCE:
            raise NotAllowed
    if investigation.action and Action(investigation.action) in ADMIN_ONLY:
        if user.role != Role.ADMIN:
            raise NotAllowed


def _require_pending(session: Session, investigation: Investigation, ttl_minutes: int) -> None:
    if expire_if_old(investigation, ttl_minutes):
        session.commit()
        raise ProposalExpired
    if investigation.status != InvestigationStatus.PROPOSED:
        raise NotPending


def _record(
    investigation: Investigation, status: InvestigationStatus, user: User, note: str
) -> None:
    investigation.status = status
    investigation.decided_by = user.id
    investigation.decided_at = datetime.now(UTC)
    # Los comentarios se ven en la API: un visitante anónimo no puede dejar texto.
    investigation.decision_note = None if user.role == Role.GUEST else note or None
