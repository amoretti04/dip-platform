from __future__ import annotations
from datetime import datetime
from apps.api.app.db.init_db import init_db
from apps.api.app.db.session import SessionLocal
from apps.api.app.services.scheduler import SourceSchedulerService
from .celery_app import celery_app

@celery_app.task(name="dip.scheduler.fanout_due_sources")
def fanout_due_sources_task() -> dict:
    init_db()
    db = SessionLocal()
    try:
        due = SourceSchedulerService().get_due_sources(db, now=datetime.utcnow())
        queued = []
        for item in due:
            celery_app.send_task("dip.run_source", args=[item.source_id])
            queued.append({"source_id": item.source_id, "reason": item.reason})
        return {"queued_count": len(queued), "queued": queued}
    finally:
        db.close()
