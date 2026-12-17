from functools import lru_cache
from uuid import UUID

from celery import shared_task

from app.core.config import get_settings
from app.data.database import create_session_factory
from app.llm.embeddings import PermanentLLMError, TransientLLMError
from app.llm.gemini import GeminiEmbeddings
from app.services import ingestion_service
from app.workers.celery_app import PROCESS_DOCUMENT

MAX_RETRIES = 5


def retry_delay(retries: int) -> int:
    return min(30 * 2**retries, 600)


@lru_cache
def session_factory():
    return create_session_factory(get_settings().database_url)


@shared_task(name=PROCESS_DOCUMENT, bind=True, max_retries=MAX_RETRIES)
def process_document(task, document_id: str) -> None:
    identifier = UUID(document_id)
    settings = get_settings()
    try:
        embedder = GeminiEmbeddings(
            settings.gemini_api_key.get_secret_value(), settings.embedding_model
        )
        ingestion_service.process(session_factory(), identifier, embedder)
    except TransientLLMError as error:
        if task.request.retries >= MAX_RETRIES:
            ingestion_service.mark_failed(session_factory(), identifier, str(error))
            return
        raise task.retry(exc=error, countdown=retry_delay(task.request.retries))
    except PermanentLLMError as error:
        ingestion_service.mark_failed(session_factory(), identifier, str(error))
    except Exception:
        ingestion_service.mark_failed(session_factory(), identifier, "Error interno")
        raise
