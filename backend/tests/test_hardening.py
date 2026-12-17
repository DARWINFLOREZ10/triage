from datetime import UTC, datetime

from fastapi.testclient import TestClient

from app.data.models import Investigation, InvestigationStatus


def enter(client, forwarded):
    return client.post("/auth/guest", headers={"X-Forwarded-For": forwarded}).status_code


def with_settings(app, settings, **changes):
    app.state.settings = settings.model_copy(update={"demo_mode": True, **changes})


def test_visitors_behind_a_proxy_have_separate_limits(app, client, settings):
    with_settings(app, settings, trusted_proxy_hops=1)
    for _ in range(settings.guests_per_hour_per_ip):
        assert enter(client, "203.0.113.1") == 201

    assert enter(client, "203.0.113.1") == 429
    assert enter(client, "203.0.113.2") == 201
    # Lo que el visitante antepone no le da un límite nuevo.
    assert enter(client, "198.51.100.9, 203.0.113.1") == 429


def test_forwarded_header_is_ignored_without_a_proxy(app, client, settings):
    with_settings(app, settings)
    for number in range(settings.guests_per_hour_per_ip):
        assert enter(client, f"203.0.113.{number}") == 201

    assert enter(client, "203.0.113.99") == 429


def test_large_and_chunked_bodies_are_rejected(client):
    large = {"email": "a@example.com", "password": "x" * 20_000}

    assert client.post("/auth/login", json=large).status_code == 413
    assert client.post("/auth/login", content=iter([b"{}"])).status_code == 411


def test_guest_comments_are_not_stored(app, settings):
    with_settings(app, settings)
    client = TestClient(app, base_url="https://testserver")
    client.post("/auth/guest")
    alert = client.post("/demo/incidents", json={"scenario": "cola"}).json()
    with app.state.session_factory() as session:
        investigation = session.query(Investigation).filter_by(alert_id=alert["id"]).one()
        investigation.status = InvestigationStatus.PROPOSED
        investigation.action = "restart_workers"
        investigation.target = "correo-worker"
        investigation.proposed_at = datetime.now(UTC)
        session.commit()
        identifier = investigation.id

    response = client.post(f"/investigations/{identifier}/reject", json={"note": "texto libre"})

    assert response.json()["decision_note"] is None


def test_remote_database_checks_the_certificate(settings):
    url = settings.model_copy(update={"postgres_sslmode": "verify-full"}).database_url

    assert url.query == {"sslmode": "verify-full", "sslrootcert": "system"}
