from uuid import UUID

from sqlalchemy.orm import Session, sessionmaker

from app.data import document_repository
from app.data.models import Chunk, DocumentStatus
from app.llm.embeddings import EmbeddingProvider, PermanentLLMError
from app.retrieval.chunking import split_text
from app.retrieval.extraction import UnreadableDocument, extract_text

FINISHED = (DocumentStatus.READY, DocumentStatus.FAILED)


def process(
    session_factory: sessionmaker[Session], document_id: UUID, embedder: EmbeddingProvider
) -> None:
    """Puede ejecutarse varias veces para el mismo documento sin duplicar fragmentos."""
    with session_factory() as session:
        document = document_repository.get(session, document_id, lock=True)
        if document is None or document.status in FINISHED:
            return
        document.status = DocumentStatus.PROCESSING
        filename, content = document.filename, document.content
        session.commit()

    try:
        texts = split_text(extract_text(filename, content))
        vectors = embedder.embed_documents(texts)
    except (UnreadableDocument, PermanentLLMError) as error:
        mark_failed(session_factory, document_id, str(error))
        return

    chunks = [
        Chunk(document_id=document_id, position=position, text=text, embedding=vector)
        for position, (text, vector) in enumerate(zip(texts, vectors, strict=True))
    ]
    with session_factory() as session:
        document = document_repository.get(session, document_id, lock=True)
        if document is None or document.status in FINISHED:
            return
        document_repository.replace_chunks(session, document_id, chunks)
        document.status = DocumentStatus.READY
        document.error = None
        document.content = None
        session.commit()


def mark_failed(session_factory: sessionmaker[Session], document_id: UUID, reason: str) -> None:
    with session_factory() as session:
        document = document_repository.get(session, document_id, lock=True)
        if document is None or document.status == DocumentStatus.READY:
            return
        document.status = DocumentStatus.FAILED
        document.error = reason[:255]
        session.commit()
