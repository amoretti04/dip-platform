from __future__ import annotations
from dataclasses import asdict

from apps.api.app.db.init_db import init_db
from apps.api.app.db.session import SessionLocal
from apps.api.app.services.pipeline import IngestionPipelineService, PermanentPipelineError
from packages.common.src.locks import RedisLockManager, SourceBusyError
from .celery_app import celery_app

MAX_RETRIES = 3

@celery_app.task(bind=True, name="dip.run_source", acks_late=True)
def run_source_task(self, source_id: str) -> dict:
    init_db()
    lock_manager = RedisLockManager()
    db = SessionLocal()
    service = IngestionPipelineService()
    try:
        with lock_manager.source_lock(source_id, ttl_seconds=1800):
            try:
                stats = service.run_source(db, source_id)
                return asdict(stats)
            except PermanentPipelineError as exc:
                service.mark_task_failure_dead_letter(db, source_id=source_id, run_id=None, error_message=str(exc), attempts=self.request.retries + 1)
                raise
            except Exception as exc:
                if self.request.retries >= MAX_RETRIES:
                    service.mark_task_failure_dead_letter(db, source_id=source_id, run_id=None, error_message=str(exc), attempts=self.request.retries + 1)
                    raise
                raise self.retry(exc=exc, countdown=min(300, 2 ** (self.request.retries + 1)))
    except SourceBusyError:
        return {"source_id": source_id, "run_status": "locked", "retries": self.request.retries}
    finally:
        db.close()

@celery_app.task(bind=True, name="dip.replay_dead_letter", acks_late=True)
def replay_dead_letter_task(self, dead_letter_id: str) -> dict:
    init_db()
    db = SessionLocal()
    try:
        service = IngestionPipelineService()
        return service.replay_dead_letter(db, dead_letter_id)
    finally:
        db.close()
