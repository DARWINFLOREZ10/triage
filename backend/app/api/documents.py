from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)

from app.api.dependencies import DbDep, SettingsDep, get_current_user, require_admin
from app.api.schemas import DocumentDetail, DocumentOut
from app.data import document_repository
from app.data.models import Document, User
from app.services import document_service

router = APIRouter(
    prefix="/documents", tags=["documents"], dependencies=[Depends(get_current_user)]
)
AdminUser = Annotated[User, Depends(require_admin)]


def find_document(document_id: UUID, db: DbDep) -> Document:
    document = document_repository.get(db, document_id)
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    return document


FoundDocument = Annotated[Document, Depends(find_document)]


@router.post("", response_model=DocumentOut, status_code=status.HTTP_202_ACCEPTED)
def upload_document(
    file: UploadFile,
    request: Request,
    response: Response,
    user: AdminUser,
    db: DbDep,
    settings: SettingsDep,
):
    data = file.file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "The file is too large")
    try:
        document, created = document_service.upload(
            db, file.filename or "", data, user.id, request.app.state.enqueue_document
        )
    except document_service.UnsupportedFormat:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only PDF, DOCX, TXT and Markdown are accepted"
        )
    except document_service.EmptyFile:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "The file is empty")
    if not created:
        response.status_code = status.HTTP_200_OK
    return document


@router.get("", response_model=list[DocumentOut])
def list_documents(
    db: DbDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return document_repository.list_recent(db, limit, offset)


@router.get("/{document_id}", response_model=DocumentDetail)
def get_document(document: FoundDocument, db: DbDep):
    summary = DocumentOut.model_validate(document).model_dump()
    return {**summary, "chunk_count": document_repository.count_chunks(db, document.id)}


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
def delete_document(document: FoundDocument, db: DbDep) -> None:
    db.delete(document)
    db.commit()
