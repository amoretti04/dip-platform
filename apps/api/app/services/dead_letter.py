from __future__ import annotations
from sqlalchemy.orm import Session
from packages.domain.src.models import DeadLetterItem

class DeadLetterService:
    def enqueue(self, db: Session, *, source_id: str, run_id: str | None, source_url: str | None, storage_key: str | None, failure_stage: str, error_message: str, payload_context: dict | None = None, retryable: bool = True) -> DeadLetterItem:
        item = DeadLetterItem(source_id=source_id, run_id=run_id, source_url=source_url, storage_key=storage_key, failure_stage=failure_stage, error_message=error_message[:4000], payload_context_json=payload_context or {}, retryable=1 if retryable else 0, status="queued")
        db.add(item)
        db.flush()
        return item
