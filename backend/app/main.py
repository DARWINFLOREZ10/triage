from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from redis import Redis

from app.api import (
    alerts,
    auth,
    conversations,
    demo,
    documents,
    health,
    investigations,
    users,
    webhooks,
)
from app.api.errors import validation_error_handler
from app.api.middleware import limit_upload_size
from app.core.config import Settings, get_settings
from app.data.database import create_session_factory
from app.llm.factory import create_provider
from app.workers.celery_app import (
    EXECUTE_ACTION,
    INVESTIGATE_ALERT,
    PROCESS_DOCUMENT,
    create_celery,
)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    show_docs = settings.app_env == "development"

    app = FastAPI(
        title="Triage",
        docs_url="/docs" if show_docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if show_docs else None,
    )
    app.state.settings = settings
    app.state.session_factory = create_session_factory(settings.database_url)
    app.state.redis = Redis.from_url(settings.redis_url)
    app.state.create_provider = lambda: create_provider(settings)
    celery = create_celery(settings)
    app.state.enqueue_document = lambda document_id: celery.send_task(
        PROCESS_DOCUMENT, args=[str(document_id)]
    )
    app.state.enqueue_investigation = lambda investigation_id: celery.send_task(
        INVESTIGATE_ALERT, args=[str(investigation_id)]
    )
    app.state.enqueue_execution = lambda investigation_id: celery.send_task(
        EXECUTE_ACTION, args=[str(investigation_id)]
    )
    app.middleware("http")(limit_upload_size)
    app.add_exception_handler(RequestValidationError, validation_error_handler)

    for module in (health, auth, users, documents, conversations, alerts, webhooks, investigations, demo):
        app.include_router(module.router)
    return app
