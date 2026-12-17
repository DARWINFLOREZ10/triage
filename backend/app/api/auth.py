from fastapi import APIRouter, HTTPException, Request, Response, status

from app.api.dependencies import SESSION_COOKIE, CurrentUser, DbDep, LimiterDep, SettingsDep
from app.api.schemas import LoginRequest, UserOut
from app.core.config import Settings
from app.core.rate_limit import AttemptLimiter
from app.core.security import create_session_token
from app.data.models import User
from app.services import auth_service, guest_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=UserOut)
def login(
    data: LoginRequest,
    request: Request,
    response: Response,
    db: DbDep,
    settings: SettingsDep,
    limiter: LimiterDep,
):
    client_ip = request.client.host if request.client else "unknown"
    attempt_key = f"{client_ip}:{data.email.lower()}"
    if not limiter.allow(attempt_key):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Demasiados intentos. Intenta más tarde."
        )

    user = auth_service.authenticate(db, data.email, data.password)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Correo o contraseña incorrectos")

    limiter.reset(attempt_key)
    set_session_cookie(response, user, settings)
    return user


@router.post("/guest", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def enter_as_guest(request: Request, response: Response, db: DbDep, settings: SettingsDep):
    """Crea un usuario temporal propio para cada visitante de la demo."""
    if not settings.demo_mode:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La demo no está activa")

    client_ip = request.client.host if request.client else "unknown"
    redis = request.app.state.redis
    per_ip = AttemptLimiter(redis, settings.guests_per_hour_per_ip, 3600)
    per_day = AttemptLimiter(redis, settings.guests_per_day, 86400)
    if not (per_ip.allow(f"guest:{client_ip}") and per_day.allow("guest:all")):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "La demo está muy solicitada. Intenta más tarde."
        )

    user = guest_service.create_guest(db, settings.guest_lifetime_hours)
    set_session_cookie(response, user, settings)
    return user


def set_session_cookie(response: Response, user: User, settings: Settings) -> None:
    token = create_session_token(
        user.id, settings.jwt_secret.get_secret_value(), settings.session_minutes
    )
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=settings.session_minutes * 60,
        httponly=True,
        secure=settings.app_env == "production",
        samesite="strict",
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user
