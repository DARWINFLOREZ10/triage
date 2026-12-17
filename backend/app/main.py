from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from redis import Redis

from app.api import auth, health, users
from app.api.errors import validation_error_handler
from app.core.config import Settings, get_settings
from app.data.database import create_session_factory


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
    app.add_exception_handler(RequestValidationError, validation_error_handler)

    for module in (health, auth, users):
        app.include_router(module.router)
    return app
