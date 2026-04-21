from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from sqlalchemy import select
from sqlalchemy.orm import Session
from packages.domain.src.models import ConnectorRun, Source, SourceSchedule

@dataclass(slots=True)
class DueSource:
    source_id: str
    interval_minutes: int | None
    reason: str

class SourceSchedulerService:
    def get_due_sources(self, db: Session, now: datetime | None = None) -> list[DueSource]:
        now = (now or datetime.utcnow()).replace(second=0, microsecond=0)
        schedules = list(db.scalars(select(SourceSchedule).join(Source).where(Source.legal_review_status != 'blocked')))
        due = []
        for schedule in schedules:
            source = schedule.source
            latest = db.scalar(
                select(ConnectorRun)
                .where(
                    ConnectorRun.source_id == source.source_id,
                    ConnectorRun.run_status.in_(['succeeded', 'partial_success'])
                )
                .order_by(ConnectorRun.finished_at.desc().nullslast(), ConnectorRun.created_at.desc())
            )
            reference_time = (latest.finished_at or latest.created_at).replace(second=0, microsecond=0) if latest else None
            if schedule.cron_expression:
                last_tick = self._latest_cron_tick(schedule.cron_expression, now, schedule.timezone or 'UTC')
                if last_tick and (reference_time is None or reference_time < last_tick):
                    due.append(DueSource(source_id=source.source_id, interval_minutes=schedule.interval_minutes, reason='cron_due'))
                continue
            if not schedule.interval_minutes:
                continue
            if reference_time is None:
                due.append(DueSource(source_id=source.source_id, interval_minutes=schedule.interval_minutes, reason='never_run'))
                continue
            if reference_time <= now - timedelta(minutes=schedule.interval_minutes):
                due.append(DueSource(source_id=source.source_id, interval_minutes=schedule.interval_minutes, reason='interval_elapsed'))
        return due

    def _latest_cron_tick(self, expression: str, now_utc: datetime, timezone_name: str) -> datetime | None:
        minute_expr, hour_expr, dom_expr, month_expr, dow_expr = expression.split()
        tz = self._zone(timezone_name)
        local_now = now_utc.replace(tzinfo=timezone.utc).astimezone(tz).replace(second=0, microsecond=0)
        for offset in range(0, 24 * 60 + 1):
            candidate_local = local_now - timedelta(minutes=offset)
            if self._cron_match(candidate_local, minute_expr, hour_expr, dom_expr, month_expr, dow_expr):
                return candidate_local.astimezone(timezone.utc).replace(tzinfo=None)
        return None

    def _zone(self, timezone_name: str) -> ZoneInfo:
        try:
            return ZoneInfo(timezone_name)
        except Exception:
            return ZoneInfo('UTC')

    def _cron_match(self, candidate: datetime, minute_expr: str, hour_expr: str, dom_expr: str, month_expr: str, dow_expr: str) -> bool:
        return (
            self._match_field(candidate.minute, minute_expr, 0, 59)
            and self._match_field(candidate.hour, hour_expr, 0, 23)
            and self._match_field(candidate.day, dom_expr, 1, 31)
            and self._match_field(candidate.month, month_expr, 1, 12)
            and self._match_field((candidate.weekday() + 1) % 7, dow_expr, 0, 6)
        )

    def _match_field(self, value: int, expression: str, minimum: int, maximum: int) -> bool:
        if expression == '*':
            return True
        allowed = set()
        for part in expression.split(','):
            if part.startswith('*/'):
                step = int(part[2:])
                allowed.update(range(minimum, maximum + 1, step))
            elif '-' in part:
                start, end = part.split('-', 1)
                allowed.update(range(int(start), int(end) + 1))
            else:
                allowed.add(int(part))
        return value in allowed
