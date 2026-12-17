import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.config import Settings
from app.data.models import Role
from app.main import create_app
from app.services import user_service

PASSWORD = "password-only-for-tests"


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings(
        app_env="production",
        postgres_db="triage_test",
        redis_url="redis://localhost:6380/15",
        jwt_secret="secret-only-for-tests-0123456789abcd",
        gemini_api_key="",
        alert_webhook_secret="alert-secret-only-for-tests-0123456789",
    )


@pytest.fixture(scope="session")
def database(settings):
    admin_url = settings.database_url.set(database="triage")
    admin = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        exists = connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = 'triage_test'")
        )
        if not exists:
            connection.execute(text("CREATE DATABASE triage_test"))
    admin.dispose()

    config = Config("alembic.ini")
    config.attributes["url"] = settings.database_url
    command.upgrade(config, "head")


@pytest.fixture
def app(settings, database):
    app = create_app(settings)
    app.state.enqueue_investigation = lambda _: None
    app.state.enqueue_execution = lambda _: None
    with app.state.session_factory() as session:
        session.execute(text("TRUNCATE users, alerts CASCADE"))
        session.commit()
    app.state.redis.flushdb()
    return app


@pytest.fixture
def client(app) -> TestClient:
    return TestClient(app, base_url="https://testserver")


@pytest.fixture
def make_user(app):
    def make(email: str = "operator@example.com", role: Role = Role.OPERATOR):
        with app.state.session_factory() as session:
            return user_service.create_user(session, email, PASSWORD, role)

    return make


@pytest.fixture
def log_in(client):
    def log_in(email: str, password: str = PASSWORD):
        return client.post("/auth/login", json={"email": email, "password": password})

    return log_in
