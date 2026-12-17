from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.data.models import Chunk, Document


def get(session: Session, document_id: UUID, *, lock: bool = False) -> Document | None:
    return session.get(Document, document_id, with_for_update=lock or None)


def get_by_hash(session: Session, sha256: str) -> Document | None:
    return session.scalar(select(Document).where(Document.sha256 == sha256))


def list_recent(session: Session, limit: int, offset: int) -> list[Document]:
    query = select(Document).order_by(Document.created_at.desc()).limit(limit).offset(offset)
    return list(session.scalars(query))


def count_chunks(session: Session, document_id: UUID) -> int:
    query = select(func.count()).select_from(Chunk).where(Chunk.document_id == document_id)
    return session.scalar(query)


def replace_chunks(session: Session, document_id: UUID, chunks: list[Chunk]) -> None:
    session.execute(delete(Chunk).where(Chunk.document_id == document_id))
    session.add_all(chunks)
