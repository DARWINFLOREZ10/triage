from sqlalchemy import Text, cast, func, select
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.orm import Session

from app.data.models import Chunk, Document, DocumentStatus

Result = tuple[Chunk, str]


def _ready_chunks():
    return (
        select(Chunk, Document.filename)
        .join(Document, Document.id == Chunk.document_id)
        .where(Document.status == DocumentStatus.READY)
    )


def by_meaning(session: Session, vector: list[float], limit: int) -> list[Result]:
    query = _ready_chunks().order_by(Chunk.embedding.cosine_distance(vector)).limit(limit)
    return [tuple(row) for row in session.execute(query)]


def by_words(session: Session, text: str, limit: int) -> list[Result]:
    # Basta con que coincida una palabra: una pregunta rara vez coincide completa.
    all_words = cast(func.plainto_tsquery("spanish", text), Text)
    any_word = cast(func.replace(all_words, "&", "|"), TSQUERY)
    query = (
        _ready_chunks()
        .where(Chunk.search.bool_op("@@")(any_word))
        .order_by(func.ts_rank_cd(Chunk.search, any_word).desc())
        .limit(limit)
    )
    return [tuple(row) for row in session.execute(query)]
