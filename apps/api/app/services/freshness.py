from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.orm import Session
from packages.domain.src.models import ConnectorRun, Source

@dataclass(slots=True)
class SourceFreshnessMetric:
    source_id: str
    name: str
    tier: int
    interval_minutes: int | None
    sla_hours: int | None
    last_success_at: datetime | None
    minutes_since_last_success: int | None
    freshness_status: str

class SourceFreshnessService:
    def list_metrics(self, db: Session, now: datetime | None = None) -> list[SourceFreshnessMetric]:
        now = now or datetime.utcnow()
        sources = list(db.scalars(select(Source).order_by(Source.tier, Source.name)))
        results = []
        for source in sources:
            schedule = source.schedules[0] if source.schedules else None
            latest = db.scalar(
                select(ConnectorRun)
                .where(
                    ConnectorRun.source_id == source.source_id,
                    ConnectorRun.run_status.in_(['succeeded', 'partial_success'])
                )
                .order_by(ConnectorRun.finished_at.desc().nullslast(), ConnectorRun.created_at.desc())
            )
            last_success_at = (latest.finished_at or latest.created_at) if latest else None
            minutes_since = int((now - last_success_at).total_seconds() // 60) if last_success_at else None
            status = 'never_run'
            if last_success_at:
                status = 'healthy'
                if schedule and schedule.interval_minutes and minutes_since is not None and minutes_since > schedule.interval_minutes * 2:
                    status = 'stale'
                elif schedule and schedule.sla_hours and minutes_since is not None and minutes_since > schedule.sla_hours * 60:
                    status = 'stale'
            results.append(SourceFreshnessMetric(
                source_id=source.source_id,
                name=source.name,
                tier=source.tier,
                interval_minutes=schedule.interval_minutes if schedule else None,
                sla_hours=schedule.sla_hours if schedule else None,
                last_success_at=last_success_at,
                minutes_since_last_success=minutes_since,
                freshness_status=status,
            ))
        return results
