from __future__ import annotations
from datetime import datetime, timedelta, timezone
from sqlalchemy import Select, desc, select
from sqlalchemy.orm import Session
from packages.domain.src.models import ConnectorRun, DeadLetterItem, Source, SourceSchedule

class OperationsService:
    def filter_runs(self, db: Session, *, source_id: str | None = None, run_status: str | None = None, limit: int = 100):
        stmt: Select = select(ConnectorRun)
        if source_id:
            stmt = stmt.where(ConnectorRun.source_id == source_id)
        if run_status:
            stmt = stmt.where(ConnectorRun.run_status == run_status)
        return list(db.scalars(stmt.order_by(desc(ConnectorRun.created_at)).limit(limit)))

    def filter_dead_letters(self, db: Session, *, source_id: str | None = None, status: str | None = None, failure_stage: str | None = None, limit: int = 100):
        stmt: Select = select(DeadLetterItem)
        if source_id:
            stmt = stmt.where(DeadLetterItem.source_id == source_id)
        if status:
            stmt = stmt.where(DeadLetterItem.status == status)
        if failure_stage:
            stmt = stmt.where(DeadLetterItem.failure_stage == failure_stage)
        return list(db.scalars(stmt.order_by(desc(DeadLetterItem.created_at)).limit(limit)))

    def stale_sources(self, db: Session, *, overdue_hours: int = 24):
        now = datetime.now(timezone.utc)
        rows = []
        for source in db.scalars(select(Source).order_by(Source.tier, Source.name)):
            last_success = db.scalar(select(ConnectorRun.created_at).where(ConnectorRun.source_id == source.source_id, ConnectorRun.run_status == 'success').order_by(desc(ConnectorRun.created_at)).limit(1))
            if last_success is None:
                rows.append({'source_id': source.source_id, 'name': source.name, 'tier': source.tier, 'status': 'never_succeeded', 'last_success_at': None, 'hours_since_success': None})
                continue
            delta_h = (now - last_success.replace(tzinfo=timezone.utc)).total_seconds() / 3600
            if delta_h >= overdue_hours:
                rows.append({'source_id': source.source_id, 'name': source.name, 'tier': source.tier, 'status': 'stale', 'last_success_at': last_success, 'hours_since_success': round(delta_h, 1)})
        return rows

    def source_health_overview(self, db: Session, *, overdue_hours: int = 24):
        stale_map = {row['source_id']: row for row in self.stale_sources(db, overdue_hours=overdue_hours)}
        items = []
        for source in db.scalars(select(Source).order_by(Source.tier, Source.name)):
            last_run = db.scalar(select(ConnectorRun).where(ConnectorRun.source_id == source.source_id).order_by(desc(ConnectorRun.created_at)).limit(1))
            dead_count = len(self.filter_dead_letters(db, source_id=source.source_id, status='pending'))
            stale = stale_map.get(source.source_id)
            items.append({'source_id': source.source_id, 'name': source.name, 'tier': source.tier, 'last_run_status': getattr(last_run, 'run_status', None), 'pending_dead_letters': dead_count, 'staleness_status': stale['status'] if stale else 'fresh', 'hours_since_success': stale['hours_since_success'] if stale else 0})
        return items
