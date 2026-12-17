from collections.abc import Callable
from datetime import UTC, datetime
from functools import partial
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.agent import loop
from app.agent.toolbox import TOOLS, Outcome, Toolbox
from app.data import alert_repository, investigation_repository
from app.data.models import Alert, Investigation, InvestigationStatus
from app.demo.scenarios import status_for
from app.llm.provider import LLMProvider
from app.retrieval.search import Fragment, hybrid_search
from app.services.expiry import expire_if_old
from app.services.llm_log import recorded_call

Enqueue = Callable[[UUID], None]

FRAGMENTS_PER_SEARCH = 4
RECENT_ALERTS = 5
ACTIVE = investigation_repository.ACTIVE


class DailyLimitReached(Exception):
    pass


def request(
    session: Session, alert_id: UUID, enqueue: Enqueue, daily_limit: int, ttl_minutes: int
) -> Investigation:
    """Creates an investigation unless the alert already has an open one."""
    investigation = investigation_repository.get_open(session, alert_id)
    if investigation is None or expire_if_old(investigation, ttl_minutes):
        session.commit()
        if investigation_repository.count_last_day(session) >= daily_limit:
            raise DailyLimitReached
        investigation = Investigation(alert_id=alert_id)
        session.add(investigation)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            return investigation_repository.get_open(session, alert_id)
    if investigation.status == InvestigationStatus.PENDING:
        enqueue(investigation.id)
    return investigation


def run(
    session_factory: sessionmaker[Session], investigation_id: UUID, provider: LLMProvider
) -> None:
    with session_factory() as session:
        investigation = investigation_repository.get(session, investigation_id, lock=True)
        if investigation is None or investigation.status not in ACTIVE:
            return
        investigation.status = InvestigationStatus.RUNNING
        alert = alert_repository.get(session, investigation.alert_id)
        session.commit()

    toolbox = Toolbox(
        alert.service,
        search=partial(_search_manuals, session_factory, provider),
        recent_alerts=partial(_recent_alerts, session_factory, alert),
        status=status_for(alert.source, alert.external_id),
    )
    record_call = partial(
        recorded_call, session_factory, "agent_step", provider.generation_model, None
    )
    agent = provider.start_agent(loop.SYSTEM_PROMPT, _describe(alert), TOOLS)
    outcome, steps = loop.run(agent, toolbox, record_call)
    _save(session_factory, investigation_id, alert, outcome, steps)


def mark_failed(
    session_factory: sessionmaker[Session], investigation_id: UUID, reason: str
) -> None:
    with session_factory() as session:
        investigation = investigation_repository.get(session, investigation_id, lock=True)
        if investigation is None or investigation.status not in ACTIVE:
            return
        investigation.status = InvestigationStatus.FAILED
        investigation.error = reason[:255]
        session.commit()


def _describe(alert: Alert) -> str:
    return (
        "Investigate this alert.\n"
        f"Service: {alert.service}\nSeverity: {alert.severity}\n"
        f"Title: {alert.title}\nDescription: {alert.description}"
    )


def _search_manuals(
    session_factory: sessionmaker[Session], provider: LLMProvider, query: str
) -> list[Fragment]:
    with recorded_call(session_factory, "embed_query", provider.embedding_model, None):
        vector = provider.embed_query(query)
    with session_factory() as session:
        return hybrid_search(session, query, vector, FRAGMENTS_PER_SEARCH)


def _recent_alerts(session_factory: sessionmaker[Session], alert: Alert) -> list[dict]:
    with session_factory() as session:
        others = alert_repository.list_for_service(session, alert.service, RECENT_ALERTS + 1)
        return [
            {"title": a.title, "severity": a.severity, "date": a.created_at.isoformat()}
            for a in others
            if a.id != alert.id
        ][:RECENT_ALERTS]


def _save(
    session_factory: sessionmaker[Session],
    investigation_id: UUID,
    alert: Alert,
    outcome: Outcome,
    steps: list[dict],
) -> None:
    with session_factory() as session:
        investigation = investigation_repository.get(session, investigation_id, lock=True)
        if investigation is None or investigation.status not in ACTIVE:
            return
        investigation.status = (
            InvestigationStatus.PROPOSED if outcome.action else InvestigationStatus.NO_ACTION
        )
        investigation.action = outcome.action
        investigation.proposed_at = datetime.now(UTC) if outcome.action else None
        # The target comes from the alert, never from what the model says.
        investigation.target = alert.service if outcome.action else None
        investigation.reason = outcome.reason
        investigation.sources = [
            {"number": f.number, "document_id": str(f.document_id), "filename": f.filename}
            for f in outcome.sources
        ]
        investigation.steps = steps
        session.commit()
