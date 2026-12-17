from collections.abc import Callable
from functools import lru_cache
from uuid import UUID

from celery import shared_task

from app.core.config import get_settings
from app.data.database import create_session_factory
from app.llm.factory import create_provider
from app.llm.provider import LLMProvider, PermanentLLMError, TransientLLMError
from app.services import execution_service, ingestion_service, investigation_service
from app.workers.celery_app import EXECUTE_ACTION, INVESTIGATE_ALERT, PROCESS_DOCUMENT

MAX_RETRIES = 5


def retry_delay(retries: int) -> int:
    return min(30 * 2**retries, 600)


@lru_cache
def session_factory():
    return create_session_factory(get_settings().database_url)


def run_with_retries(
    task,
    identifier: UUID,
    job: Callable[..., None],
    mark_failed: Callable[..., None],
) -> None:
    try:
        provider: LLMProvider = create_provider(get_settings())
        job(session_factory(), identifier, provider)
    except TransientLLMError as error:
        if task.request.retries >= MAX_RETRIES:
            mark_failed(session_factory(), identifier, str(error))
            return
        raise task.retry(exc=error, countdown=retry_delay(task.request.retries))
    except PermanentLLMError as error:
        mark_failed(session_factory(), identifier, str(error))
    except Exception:
        mark_failed(session_factory(), identifier, "Error interno")
        raise


@shared_task(name=PROCESS_DOCUMENT, bind=True, max_retries=MAX_RETRIES)
def process_document(task, document_id: str) -> None:
    run_with_retries(
        task, UUID(document_id), ingestion_service.process, ingestion_service.mark_failed
    )


@shared_task(name=INVESTIGATE_ALERT, bind=True, max_retries=MAX_RETRIES)
def investigate_alert(task, investigation_id: str) -> None:
    run_with_retries(
        task,
        UUID(investigation_id),
        investigation_service.run,
        investigation_service.mark_failed,
    )


@shared_task(name=EXECUTE_ACTION)
def execute_action(investigation_id: str) -> None:
    # Sin reintentos: repetir una acción es peor que dejarla marcada como fallida.
    execution_service.run(session_factory(), UUID(investigation_id))
