from collections.abc import Callable
from hashlib import sha256
from pathlib import PurePosixPath
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.data import document_repository
from app.data.models import Document, DocumentStatus
from app.retrieval.extraction import SUPPORTED_EXTENSIONS, extension_of

Enqueue = Callable[[UUID], None]


class UnsupportedFormat(Exception):
    pass


class EmptyFile(Exception):
    pass


def clean_filename(filename: str) -> str:
    name = PurePosixPath(filename.replace("\\", "/")).name
    name = "".join(character for character in name if character.isprintable())
    extension = extension_of(name)
    return name if len(name) <= 255 else name[: 255 - len(extension)] + extension


def upload(
    session: Session, filename: str, data: bytes, user_id: UUID, enqueue: Enqueue
) -> tuple[Document, bool]:
    """Returns the document and whether it is new. Identical content is stored once."""
    filename = clean_filename(filename)
    if extension_of(filename) not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFormat
    if not data:
        raise EmptyFile

    digest = sha256(data).hexdigest()
    existing = document_repository.get_by_hash(session, digest)
    if existing:
        _retry_if_unfinished(session, existing, data, enqueue)
        return existing, False

    document = Document(
        filename=filename,
        sha256=digest,
        size_bytes=len(data),
        content=data,
        uploaded_by=user_id,
    )
    session.add(document)
    try:
        session.commit()
    except IntegrityError:
        # Another request uploaded the same file at the same time.
        session.rollback()
        return document_repository.get_by_hash(session, digest), False
    enqueue(document.id)
    return document, True


def _retry_if_unfinished(
    session: Session, document: Document, data: bytes, enqueue: Enqueue
) -> None:
    if document.status not in (DocumentStatus.PENDING, DocumentStatus.FAILED):
        return
    document.status = DocumentStatus.PENDING
    document.error = None
    document.content = data
    session.commit()
    enqueue(document.id)
