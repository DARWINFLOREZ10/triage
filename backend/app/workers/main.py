from app.core.config import get_settings
from app.workers.celery_app import create_celery

celery = create_celery(get_settings())
