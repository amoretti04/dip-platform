from __future__ import annotations
from sqlalchemy import Select, select
from sqlalchemy.orm import Session
from packages.domain.src.models import DeadLetterItem, SourceIncident

class IncidentService:
    def list_incidents(self, db: Session, *, source_id: str | None = None, owner: str | None = None, status: str | None = None, limit: int = 100):
        stmt: Select = select(SourceIncident)
        if source_id:
            stmt = stmt.where(SourceIncident.source_id == source_id)
        if owner:
            stmt = stmt.where(SourceIncident.owner == owner)
        if status:
            stmt = stmt.where(SourceIncident.status == status)
        return list(db.scalars(stmt.order_by(SourceIncident.created_at.desc()).limit(limit)))

    def create_or_update_incident(self, db: Session, *, source_id: str, dead_letter_id: str | None = None, owner: str | None = None, status: str = 'open', notes: str | None = None) -> SourceIncident:
        incident = None
        if dead_letter_id:
            incident = db.scalar(select(SourceIncident).where(SourceIncident.dead_letter_id == dead_letter_id))
        if incident is None:
            incident = SourceIncident(source_id=source_id, dead_letter_id=dead_letter_id, owner=owner, status=status, notes=notes)
            db.add(incident)
            db.flush()
            return incident
        if owner is not None:
            incident.owner = owner
        if status is not None:
            incident.status = status
        if notes is not None:
            incident.notes = notes
        return incident

    def dead_letter_detail(self, db: Session, dead_letter_id: str):
        dead = db.get(DeadLetterItem, dead_letter_id)
        if dead is None:
            raise ValueError('dead letter not found')
        incident = db.scalar(select(SourceIncident).where(SourceIncident.dead_letter_id == dead_letter_id))
        return {'dead_letter': dead, 'incident': incident}
