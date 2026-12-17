from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.rate_limit import AttemptLimiter
from app.core.security import read_session_token
from app.data import user_repository
from app.data.models import Role, User

SESSION_COOKIE = "session"


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_db(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session


def get_login_limiter(request: Request) -> AttemptLimiter:
    settings = get_app_settings(request)
    return AttemptLimiter(
        request.app.state.redis, settings.login_max_attempts, settings.login_window_seconds
    )


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
DbDep = Annotated[Session, Depends(get_db)]
LimiterDep = Annotated[AttemptLimiter, Depends(get_login_limiter)]


def get_request_limiter(request: Request) -> AttemptLimiter:
    settings = get_app_settings(request)
    return AttemptLimiter(request.app.state.redis, settings.api_requests_per_minute, 60)


def get_current_user(
    request: Request,
    db: DbDep,
    settings: SettingsDep,
    limiter: Annotated[AttemptLimiter, Depends(get_request_limiter)],
) -> User:
    token = request.cookies.get(SESSION_COOKIE, "")
    user_id = read_session_token(token, settings.jwt_secret.get_secret_value())
    user = user_repository.get_by_id(db, user_id) if user_id else None
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sesión no válida")
    if not limiter.allow(f"api:{user.id}"):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Demasiadas peticiones")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> User:
    if user.role is not Role.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No tienes permiso")
    return user


def require_staff(user: CurrentUser) -> User:
    if user.role == Role.GUEST:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No disponible para invitados")
    return user
