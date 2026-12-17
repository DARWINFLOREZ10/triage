from fastapi import APIRouter, HTTPException, Request, Response, status

from app.api.dependencies import SESSION_COOKIE, CurrentUser, DbDep, LimiterDep, SettingsDep
from app.api.schemas import LoginRequest, UserOut
from app.core.security import create_session_token
from app.services import auth_service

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
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user
