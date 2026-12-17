from app.workers.celery_app import (
    EXECUTE_ACTION,
    INVESTIGATE_ALERT,
    PROCESS_DOCUMENT,
    create_celery,
)
from app.workers.tasks import retry_delay


def test_processing_task_is_registered(settings):
    celery = create_celery(settings)

    celery.loader.import_default_modules()

    assert {PROCESS_DOCUMENT, INVESTIGATE_ALERT, EXECUTE_ACTION} <= set(celery.tasks)


def test_retry_delay_grows_up_to_a_limit():
    assert [retry_delay(n) for n in range(6)] == [30, 60, 120, 240, 480, 600]
