import logging
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session, sessionmaker

from app.agent.catalog import Action
from app.data import investigation_repository
from app.data.models import InvestigationStatus
from app.execution import simulator

logger = logging.getLogger(__name__)


def run(
    session_factory: sessionmaker[Session],
    investigation_id: UUID,
    execute=simulator.execute,
) -> None:
    """Ejecuta una acción aprobada como máximo una vez."""
    with session_factory() as session:
        investigation = investigation_repository.get(session, investigation_id, lock=True)
        if investigation is None or investigation.status != InvestigationStatus.APPROVED:
            return
        # Se marca antes de ejecutar: una segunda entrega ya no la encuentra aprobada.
        investigation.status = InvestigationStatus.EXECUTING
        action, target = Action(investigation.action), investigation.target
        session.commit()

    try:
        result = execute(action, target)
        status = InvestigationStatus.EXECUTED
    except Exception:
        logger.exception("Falló la acción de la investigación %s", investigation_id)
        result, status = "La acción falló", InvestigationStatus.EXECUTION_FAILED

    with session_factory() as session:
        investigation = investigation_repository.get(session, investigation_id, lock=True)
        investigation.status = status
        investigation.execution_result = result[:255]
        investigation.executed_at = datetime.now(UTC)
        session.commit()
