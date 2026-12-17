from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.data.database import create_session_factory
from app.data.models import DocumentStatus, Role, User
from app.llm.provider import LLMProvider
from app.services import document_service, ingestion_service, user_service

BACKEND = Path(__file__).resolve().parents[1]
MANUALS = BACKEND.parent / "samples"
DATASET = BACKEND / "evals" / "dataset"
DATABASE = "triage_eval"


def manual_paths() -> list[Path]:
    folders = (MANUALS, DATASET / "manuals", DATASET / "traps")
    return sorted(path for folder in folders for path in folder.glob("*.md"))


def prepare_database(settings: Settings) -> sessionmaker[Session]:
    """Creates a separate database and empties it; development data is left alone."""
    admin = create_engine(settings.database_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        query = text("SELECT 1 FROM pg_database WHERE datname = :name")
        if not connection.scalar(query, {"name": DATABASE}):
            connection.execute(text(f"CREATE DATABASE {DATABASE}"))
    admin.dispose()

    url = settings.database_url.set(database=DATABASE)
    config = Config(str(BACKEND / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND / "migrations"))
    config.attributes["url"] = url
    command.upgrade(config, "head")

    factory = create_session_factory(url)
    with factory() as session:
        assert session.scalar(text("SELECT current_database()")) == DATABASE
        session.execute(text("TRUNCATE users, alerts, llm_calls CASCADE"))
        session.commit()
    return factory


def load_manuals(factory: sessionmaker[Session], provider: LLMProvider) -> User:
    with factory() as session:
        user = user_service.create_user(
            session, "evals@example.com", "only-for-local-evaluation", Role.ADMIN
        )
    for path in manual_paths():
        with factory() as session:
            document, _ = document_service.upload(
                session, path.name, path.read_bytes(), user.id, lambda _: None
            )
        ingestion_service.process(factory, document.id, provider)
        with factory() as session:
            if session.get(type(document), document.id).status != DocumentStatus.READY:
                raise SystemExit(f"Could not process {path.name}")
    return user
