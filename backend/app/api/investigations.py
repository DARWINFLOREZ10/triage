from contextlib import contextmanager
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.api.dependencies import CurrentUser, DbDep, SettingsDep, get_current_user
from app.api.schemas import Decision, InvestigationOut
from app.data import investigation_repository
from app.data.models import InvestigationStatus
from app.services import decision_service

router = APIRouter(
    prefix="/investigations", tags=["investigations"], dependencies=[Depends(get_current_user)]
)

ERRORS = {
    decision_service.NotFound: (status.HTTP_404_NOT_FOUND, "Investigación no encontrada"),
    decision_service.NotAllowed: (
        status.HTTP_403_FORBIDDEN,
        "Esta acción requiere un administrador",
    ),
    decision_service.NotPending: (
        status.HTTP_409_CONFLICT,
        "No hay ninguna propuesta pendiente de decisión",
    ),
    decision_service.ProposalExpired: (
        status.HTTP_409_CONFLICT,
        "La propuesta caducó. Investiga la alerta de nuevo.",
    ),
}


@contextmanager
def decision_errors():
    try:
        yield
    except tuple(ERRORS) as error:
        code, detail = ERRORS[type(error)]
        raise HTTPException(code, detail)


@router.get("", response_model=list[InvestigationOut])
def list_investigations(
    db: DbDep,
    state: InvestigationStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=100),
):
    return investigation_repository.list_recent(db, state, limit)


@router.post("/{investigation_id}/approve", response_model=InvestigationOut)
def approve(
    investigation_id: UUID,
    data: Decision,
    request: Request,
    user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
):
    with decision_errors():
        return decision_service.approve(
            db,
            investigation_id,
            user,
            data.note,
            request.app.state.enqueue_execution,
            settings.proposal_ttl_minutes,
        )


@router.post("/{investigation_id}/reject", response_model=InvestigationOut)
def reject(
    investigation_id: UUID, data: Decision, user: CurrentUser, db: DbDep, settings: SettingsDep
):
    with decision_errors():
        return decision_service.reject(
            db, investigation_id, user, data.note, settings.proposal_ttl_minutes
        )
