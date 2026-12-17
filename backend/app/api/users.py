from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import DbDep, require_admin
from app.api.schemas import UserCreate, UserOut
from app.services import user_service

router = APIRouter(prefix="/users", tags=["users"], dependencies=[Depends(require_admin)])


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(data: UserCreate, db: DbDep):
    try:
        return user_service.create_user(db, data.email, data.password, data.role)
    except user_service.EmailAlreadyExists:
        raise HTTPException(status.HTTP_409_CONFLICT, "That email is already registered")
