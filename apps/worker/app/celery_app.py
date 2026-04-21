from celery import Celery
from packages.common.src.config import get_settings

settings = get_settings()
celery_app = Celery("dip-worker", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.update(
    task_default_queue="dip",
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_track_started=True,
    broker_connection_retry_on_startup=True,
)
celery_app.autodiscover_tasks(["apps.worker.app"])
