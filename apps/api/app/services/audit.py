from __future__ import annotations
from sqlalchemy import select
from sqlalchemy.orm import Session
from packages.domain.src.models import AuditLog, User

class AuditService:
    def log(self, db: Session, *, actor: User | None, action: str, target_type: str, target_id: str, metadata_json: dict | None = None) -> AuditLog:
        row = AuditLog(actor_user_id=getattr(actor, 'id', None), action=action, target_type=target_type, target_id=target_id, metadata_json=metadata_json or {})
        db.add(row)
        db.flush()
        return row

    def list_logs(self, db: Session, *, action: str | None = None, target_type: str | None = None, limit: int = 200):
        stmt = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
        if action:
            stmt = stmt.where(AuditLog.action == action)
        if target_type:
            stmt = stmt.where(AuditLog.target_type == target_type)
        return list(db.scalars(stmt))
