from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def client_for(app_env: str) -> TestClient:
    return TestClient(create_app(Settings(app_env=app_env)))


def test_health_responds_ok():
    response = client_for("production").get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_docs_are_hidden_in_production():
    client = client_for("production")

    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
