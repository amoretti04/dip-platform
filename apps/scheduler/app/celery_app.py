from celery import Celery
from celery.schedules import crontab
from packages.common.src.config import get_settings

settings = get_settings()
celery_app = Celery("dip-scheduler", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.beat_schedule = {
    "fanout-due-sources-every-5-minutes": {
        "task": "dip.scheduler.fanout_due_sources",
        "schedule": crontab(minute="*/5"),
    }
}
celery_app.conf.timezone = "UTC"
celery_app.autodiscover_tasks(["apps.scheduler.app"])
