from celery import Celery

from app.core.config import Settings

PROCESS_DOCUMENT = "documents.process"
INVESTIGATE_ALERT = "alerts.investigate"
EXECUTE_ACTION = "actions.execute"


def create_celery(settings: Settings) -> Celery:
    celery = Celery(broker=settings.redis_url)
    celery.conf.update(
        # Las tareas se importan por módulo para que existan en cada proceso hijo.
        imports=("app.workers.tasks",),
        task_ignore_result=True,
        # La tarea se confirma al terminar: si el proceso muere, se vuelve a entregar.
        task_acks_late=True,
        task_reject_on_worker_lost=True,
        worker_prefetch_multiplier=1,
        broker_connection_retry_on_startup=True,
        broker_transport_options={"socket_timeout": 5, "socket_connect_timeout": 5},
    )
    return celery
