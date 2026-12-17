from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import DbDep, get_current_user
from app.api.schemas import AlertOut
from app.data import alert_repository

router = APIRouter(prefix="/alerts", tags=["alerts"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[AlertOut])
def list_alerts(
    db: DbDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return alert_repository.list_recent(db, limit, offset)


@router.get("/{alert_id}", response_model=AlertOut)
def get_alert(alert_id: UUID, db: DbDep):
    alert = alert_repository.get(db, alert_id)
    if alert is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alerta no encontrada")
    return alert
