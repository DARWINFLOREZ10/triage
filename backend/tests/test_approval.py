from datetime import UTC, datetime, timedelta

import pytest

from app.data import investigation_repository
from app.data.models import Investigation, InvestigationStatus, Role, Severity
from app.services import alert_service, execution_service, investigation_service


@pytest.fixture
def alert(app):
    with app.state.session_factory() as session:
        return alert_service.receive(
            session,
            source="monitor",
            external_id="a-1",
            title="Cola atascada",
            description="",
            severity=Severity.HIGH,
            service="correo-worker",
        )[0]


@pytest.fixture
def proposal(app, alert):
    def proposal(action: str = "restart_workers", minutes_ago: int = 0):
        with app.state.session_factory() as session:
            investigation = Investigation(
                alert_id=alert.id,
                status=InvestigationStatus.PROPOSED,
                action=action,
                target=alert.service,
                proposed_at=datetime.now(UTC) - timedelta(minutes=minutes_ago),
            )
            session.add(investigation)
            session.commit()
            return investigation.id

    return proposal


@pytest.fixture
def queue(app) -> list:
    queued = []
    app.state.enqueue_execution = queued.append
    return queued


@pytest.fixture
def operator(make_user, log_in):
    user = make_user()
    log_in(user.email)
    return user


def state(app, investigation_id):
    with app.state.session_factory() as session:
        return investigation_repository.get(session, investigation_id)


def decide(client, investigation_id, verb: str = "approve"):
    return client.post(f"/investigations/{investigation_id}/{verb}", json={"note": "Revisado"})


def test_approval_records_who_decided(app, client, operator, proposal, queue):
    investigation = proposal()

    response = decide(client, investigation)

    assert response.json()["status"] == "approved"
    assert response.json()["decided_by"] == str(operator.id)
    assert response.json()["decision_note"] == "Revisado"
    assert queue == [investigation]


def test_approving_twice_executes_once(app, client, operator, proposal, queue):
    investigation = proposal()
    executions = []
    decide(client, investigation)
    decide(client, investigation)

    for queued in queue:
        execution_service.run(
            app.state.session_factory, queued, lambda a, t: executions.append((a, t)) or "hecho"
        )

    assert executions == [("restart_workers", "correo-worker")]
    assert state(app, investigation).status == "executed"
    assert decide(client, investigation).status_code == 409


def test_nothing_runs_without_approval(app, proposal):
    investigation = proposal()

    execution_service.run(app.state.session_factory, investigation)

    assert state(app, investigation).status == "proposed"


def test_rejected_proposals_cannot_be_approved(app, client, operator, proposal, queue):
    investigation = proposal()

    assert decide(client, investigation, "reject").json()["status"] == "rejected"
    assert decide(client, investigation).status_code == 409
    assert queue == []


def test_old_proposals_expire(app, client, operator, proposal, queue):
    investigation = proposal(minutes_ago=31)

    assert decide(client, investigation).status_code == 409
    assert state(app, investigation).status == "expired"
    assert queue == []


def test_risky_actions_need_an_admin(client, proposal, queue, make_user, log_in):
    investigation = proposal("rollback_deploy")
    log_in(make_user().email)
    assert decide(client, investigation).status_code == 403

    log_in(make_user("admin@example.com", Role.ADMIN).email)

    assert decide(client, investigation).status_code == 200


def test_failed_execution_is_recorded_and_not_repeated(app, client, operator, proposal, queue):
    investigation = proposal()
    decide(client, investigation)

    def broken(action, target):
        raise RuntimeError("detalle interno")

    execution_service.run(app.state.session_factory, investigation, broken)
    execution_service.run(app.state.session_factory, investigation)

    result = state(app, investigation)
    assert (result.status, result.execution_result) == ("execution_failed", "La acción falló")


def test_alert_with_an_open_proposal_is_not_investigated_again(app, alert, proposal):
    investigation = proposal()
    queued = []

    with app.state.session_factory() as session:
        same = investigation_service.request(session, alert.id, queued.append, 50, 30)

    assert same.id == investigation
    assert queued == []


def test_expired_proposal_allows_a_new_investigation(app, alert, proposal):
    old = proposal(minutes_ago=31)

    with app.state.session_factory() as session:
        new = investigation_service.request(session, alert.id, lambda _: None, 50, 30)

    assert new.id != old
    assert state(app, old).status == "expired"


def test_decisions_require_a_session(client, proposal):
    assert decide(client, proposal()).status_code == 401
    assert client.get("/investigations").status_code == 401
