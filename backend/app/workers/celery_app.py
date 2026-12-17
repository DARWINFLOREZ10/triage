from celery import Celery

from app.core.config import Settings

PROCESS_DOCUMENT = "documents.process"
INVESTIGATE_ALERT = "alerts.investigate"
EXECUTE_ACTION = "actions.execute"


def create_celery(settings: Settings) -> Celery:
    celery = Celery(broker=settings.redis_url)
    celery.conf.update(
        # Tasks are imported by module so they exist in every child process.
        imports=("app.workers.tasks",),
        task_ignore_result=True,
        # Tasks are acknowledged when done: if the process dies, they are delivered again.
        task_acks_late=True,
        task_reject_on_worker_lost=True,
        worker_prefetch_multiplier=1,
        broker_connection_retry_on_startup=True,
        broker_transport_options={"socket_timeout": 5, "socket_connect_timeout": 5},
    )
    return celery
