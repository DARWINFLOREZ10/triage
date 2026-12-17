import json
from time import time

import pytest

from app.core.signatures import sign

ALERT = {
    "source": "monitor",
    "external_id": "a-1",
    "title": "Cola atascada",
    "severity": "high",
    "service": "correo-worker",
}


@pytest.fixture
def send(client, settings):
    def send(alert: dict = ALERT, *, age: int = 0, secret: str | None = None, body=None):
        content = body if body is not None else json.dumps(alert).encode()
        timestamp = str(int(time()) - age)
        key = secret or settings.alert_webhook_secret.get_secret_value()
        headers = {"X-Timestamp": timestamp, "X-Signature": sign(key, timestamp, content)}
        return client.post("/webhooks/alerts", content=content, headers=headers)

    return send


def test_signed_alert_is_stored(send):
    response = send()

    assert response.status_code == 202
    assert response.json()["service"] == "correo-worker"


def test_resending_does_not_duplicate(send, client, make_user, log_in):
    first = send()
    second = send()

    log_in(make_user().email)

    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]
    assert len(client.get("/alerts").json()) == 1


@pytest.mark.parametrize(
    "options",
    [{"secret": "otra-clave-que-no-es-la-compartida-000"}, {"age": 600}, {"age": -600}],
)
def test_bad_or_old_signatures_are_rejected(send, options):
    assert send(**options).status_code == 401


def test_unsigned_request_is_rejected(client):
    assert client.post("/webhooks/alerts", json=ALERT).status_code == 401


def test_tampered_body_is_rejected(client, settings):
    timestamp = str(int(time()))
    signature = sign(
        settings.alert_webhook_secret.get_secret_value(), timestamp, json.dumps(ALERT).encode()
    )

    response = client.post(
        "/webhooks/alerts",
        content=json.dumps({**ALERT, "severity": "critical"}),
        headers={"X-Timestamp": timestamp, "X-Signature": signature},
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "change",
    [{"severity": "urgente"}, {"service": "rm -rf /"}, {"extra": "campo"}, {"title": ""}],
)
def test_invalid_alerts_are_rejected(send, change):
    assert send({**ALERT, **change}).status_code == 422


def test_large_alerts_are_rejected(send):
    assert send(body=b"x" * 20_000).status_code == 413


def test_alerts_require_a_session(client):
    assert client.get("/alerts").status_code == 401
