from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.api.dependencies import DbDep, SettingsDep, get_current_user, require_staff
from app.api.schemas import AlertOut, InvestigationOut
from app.data import alert_repository, investigation_repository
from app.data.models import Alert
from app.services import investigation_service

router = APIRouter(prefix="/alerts", tags=["alerts"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[AlertOut])
def list_alerts(
    db: DbDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return alert_repository.list_recent(db, limit, offset)


def find_alert(alert_id: UUID, db: DbDep) -> Alert:
    alert = alert_repository.get(db, alert_id)
    if alert is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alerta no encontrada")
    return alert


FoundAlert = Annotated[Alert, Depends(find_alert)]


@router.get("/{alert_id}", response_model=AlertOut)
def get_alert(alert: FoundAlert):
    return alert


@router.get("/{alert_id}/investigations", response_model=list[InvestigationOut])
def list_investigations(alert: FoundAlert, db: DbDep):
    return investigation_repository.list_for_alert(db, alert.id, limit=20)


@router.post(
    "/{alert_id}/investigate",
    response_model=InvestigationOut,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_staff)],
)
def investigate(alert: FoundAlert, request: Request, db: DbDep, settings: SettingsDep):
    try:
        return investigation_service.request(
            db, alert.id, request.app.state.enqueue_investigation,
            settings.investigations_per_day, settings.proposal_ttl_minutes,
        )
    except investigation_service.DailyLimitReached:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Se alcanzó el límite diario de investigaciones"
        )
