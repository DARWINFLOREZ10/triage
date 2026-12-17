from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.data.models import Investigation, InvestigationStatus, Role, Severity, User
from app.demo.scenarios import status_for
from app.services import alert_service, guest_service


@pytest.fixture
def demo(app, settings):
    app.state.settings = settings.model_copy(update={"demo_mode": True})


@pytest.fixture
def guest(demo, client):
    return client.post("/auth/guest").json()


def proposal(app, alert_id, action="restart_workers"):
    with app.state.session_factory() as session:
        investigation = Investigation(
            alert_id=alert_id,
            status=InvestigationStatus.PROPOSED,
            action=action,
            target="email-worker",
            proposed_at=datetime.now(UTC),
        )
        session.add(investigation)
        session.commit()
        return investigation.id


def test_guest_access_is_closed_by_default(client):
    assert client.post("/auth/guest").status_code == 404
    assert client.get("/demo").json() == {"enabled": False, "scenarios": []}


def test_each_visitor_gets_a_separate_user(app, demo):
    first, second = (
        TestClient(app, base_url="https://testserver").post("/auth/guest").json()
        for _ in range(2)
    )

    assert first["role"] == second["role"] == "guest"
    assert first["id"] != second["id"]


def test_guests_per_visitor_are_limited(demo, client, settings):
    for _ in range(settings.guests_per_hour_per_ip):
        assert client.post("/auth/guest").status_code == 201

    assert client.post("/auth/guest").status_code == 429


def test_guest_cannot_log_in_with_the_form(guest, client):
    response = client.post("/auth/login", json={"email": guest["email"], "password": "!"})

    assert response.status_code in (401, 422)


@pytest.mark.parametrize(
    "method, path, body",
    [
        ("post", "/users", {"email": "a@example.com", "password": "a-long-enough-password"}),
        ("delete", "/documents/00000000-0000-0000-0000-000000000000", None),
        ("post", "/alerts/00000000-0000-0000-0000-000000000000/investigate", None),
    ],
)
def test_guest_cannot_manage_the_system(guest, client, method, path, body):
    response = client.request(method, path, json=body)

    assert response.status_code in (403, 404)


def test_admins_cannot_create_guests_by_hand(make_user, log_in, client):
    log_in(make_user("admin@example.com", Role.ADMIN).email)
    body = {"email": "x@example.com", "password": "a-long-enough-password", "role": "guest"}

    assert client.post("/users", json=body).status_code == 422


def test_guest_runs_the_demo_flow(app, guest, client):
    queued = []
    app.state.enqueue_investigation = queued.append

    alert = client.post("/demo/incidents", json={"scenario": "queue"})
    investigation = client.get(f"/alerts/{alert.json()['id']}/investigations").json()[0]

    assert alert.status_code == 201
    assert len(queued) == 1
    assert investigation["status"] == "pending"


def test_guest_decides_only_on_demo_incidents(app, guest, client):
    demo_alert = client.post("/demo/incidents", json={"scenario": "certificate"}).json()
    with app.state.session_factory() as session:
        real, _ = alert_service.receive(
            session,
            source="monitor",
            external_id="real-1",
            title="Real alert",
            description="",
            severity=Severity.HIGH,
            service="email-worker",
        )

    foreign = proposal(app, real.id)
    assert client.post(f"/investigations/{foreign}/approve", json={}).status_code == 403
    with app.state.session_factory() as session:
        pending = session.scalar(
            select(Investigation).where(Investigation.alert_id == demo_alert["id"])
        )
        pending.status = InvestigationStatus.FAILED
        session.commit()
    own = proposal(app, demo_alert["id"])
    assert client.post(f"/investigations/{own}/approve", json={}).status_code == 200


def test_guest_cannot_reject_real_proposals_or_approve_risky_ones(app, guest, client):
    with app.state.session_factory() as session:
        real, _ = alert_service.receive(
            session,
            source="monitor",
            external_id="real-2",
            title="Real alert",
            description="",
            severity=Severity.HIGH,
            service="email-worker",
        )
    real_proposal = proposal(app, real.id)

    assert client.post(f"/investigations/{real_proposal}/reject", json={}).status_code == 403

    alert = client.post("/demo/incidents", json={"scenario": "certificate"}).json()
    with app.state.session_factory() as session:
        session.scalar(
            select(Investigation).where(Investigation.alert_id == alert["id"])
        ).status = InvestigationStatus.FAILED
        session.commit()
    risky = proposal(app, alert["id"], "rollback_deploy")

    assert client.post(f"/investigations/{risky}/approve", json={}).status_code == 403


def test_demo_incidents_are_limited_and_closed(guest, client, settings):
    assert client.post("/demo/incidents", json={"scenario": "other"}).status_code == 422
    for _ in range(settings.demo_incidents_per_minute):
        client.post("/demo/incidents", json={"scenario": "queue"})

    assert client.post("/demo/incidents", json={"scenario": "queue"}).status_code == 429


def test_old_guests_are_removed(app, database):
    with app.state.session_factory() as session:
        old = guest_service.create_guest(session, 24)
        old.created_at = datetime.now(UTC) - timedelta(hours=25)
        session.commit()
        guest_service.create_guest(session, 24)
        remaining = list(session.scalars(select(User.id)))

    assert old.id not in remaining
    assert len(remaining) == 1


def test_demo_status_matches_the_incident():
    assert status_for("demo", "queue-1a2b")["active_instances"] == 0
    assert status_for("monitor", "queue-1a2b") is None
