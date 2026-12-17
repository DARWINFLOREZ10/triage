from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, status
from kombu.exceptions import OperationalError
from pydantic import BaseModel

from app.api.dependencies import CurrentUser, DbDep, SettingsDep, get_current_user
from app.api.schemas import AlertOut
from app.core.rate_limit import AttemptLimiter
from app.demo.scenarios import DEMO_SOURCE, SCENARIOS
from app.services import alert_service, investigation_service

router = APIRouter(prefix="/demo", tags=["demo"])


class Scenario(BaseModel):
    id: str
    label: str


class DemoStatus(BaseModel):
    enabled: bool
    scenarios: list[Scenario]


class IncidentRequest(BaseModel):
    scenario: str


def require_demo(settings: SettingsDep) -> None:
    if not settings.demo_mode:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La demo no está activa")


@router.get("", response_model=DemoStatus)
def demo_status(settings: SettingsDep):
    """Pública: la pantalla de entrada la usa para mostrar el botón de invitado."""
    scenarios = SCENARIOS.items() if settings.demo_mode else []
    return {
        "enabled": settings.demo_mode,
        "scenarios": [{"id": key, "label": value["label"]} for key, value in scenarios],
    }


@router.post(
    "/incidents",
    response_model=AlertOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_demo), Depends(get_current_user)],
)
def simulate_incident(
    data: IncidentRequest, request: Request, user: CurrentUser, db: DbDep, settings: SettingsDep
):
    scenario = SCENARIOS.get(data.scenario)
    if scenario is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Incidente desconocido")

    redis = request.app.state.redis
    per_user = AttemptLimiter(redis, settings.demo_incidents_per_minute, 60)
    per_day = AttemptLimiter(redis, settings.demo_incidents_per_day, 86400)
    if not (per_user.allow(f"demo:{user.id}") and per_day.allow("demo:all")):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Demasiados incidentes simulados. Espera un poco."
        )

    fields = ("title", "description", "severity", "service")
    alert, _ = alert_service.receive(
        db,
        source=DEMO_SOURCE,
        external_id=f"{data.scenario}-{uuid4().hex[:8]}",
        **{name: scenario[name] for name in fields},
    )
    try:
        investigation_service.request(
            db,
            alert.id,
            request.app.state.enqueue_investigation,
            settings.investigations_per_day,
            settings.proposal_ttl_minutes,
        )
    except (investigation_service.DailyLimitReached, OperationalError):
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "No se puede investigar ahora. Intenta más tarde."
        )
    return alert
