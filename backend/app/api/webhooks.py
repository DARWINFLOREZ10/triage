import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from kombu.exceptions import OperationalError
from pydantic import ValidationError

from app.api.dependencies import DbDep, SettingsDep
from app.api.schemas import AlertIn, AlertOut
from app.core import signatures
from app.core.rate_limit import AttemptLimiter
from app.services import alert_service, investigation_service

MAX_BODY_BYTES = 16 * 1024
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


async def read_signed_alert(request: Request, settings: SettingsDep) -> AlertIn:
    client_ip = request.client.host if request.client else "unknown"
    limiter = AttemptLimiter(request.app.state.redis, settings.alerts_per_minute, 60)
    if not limiter.allow(f"webhook:{client_ip}"):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Demasiadas peticiones")

    secret = settings.alert_webhook_secret.get_secret_value()
    if len(secret) < 32:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Las alertas no están activas")

    length = request.headers.get("content-length", "")
    if not length.isdecimal():
        raise HTTPException(status.HTTP_411_LENGTH_REQUIRED, "Falta Content-Length")
    if int(length) > MAX_BODY_BYTES:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "La alerta es demasiado grande")
    body = await request.body()

    # La firma se comprueba antes de interpretar el contenido.
    if not signatures.is_valid(
        secret,
        request.headers.get("x-timestamp", ""),
        body,
        request.headers.get("x-signature", ""),
        settings.alert_signature_tolerance_seconds,
    ):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Firma no válida")

    try:
        return AlertIn.model_validate_json(body)
    except ValidationError as error:
        raise RequestValidationError(error.errors()) from error


@router.post("/alerts", response_model=AlertOut, status_code=status.HTTP_202_ACCEPTED)
def receive_alert(
    data: Annotated[AlertIn, Depends(read_signed_alert)],
    request: Request,
    response: Response,
    db: DbDep,
    settings: SettingsDep,
):
    alert, created = alert_service.receive(db, **data.model_dump())
    if not created:
        response.status_code = status.HTTP_200_OK
        return alert
    try:
        investigation_service.request(
            db, alert.id, request.app.state.enqueue_investigation,
            settings.investigations_per_day, settings.proposal_ttl_minutes,
        )
    except (investigation_service.DailyLimitReached, OperationalError):
        # La alerta queda guardada y se puede investigar más tarde.
        logger.warning("Alerta %s recibida sin investigar", alert.id)
    return alert
