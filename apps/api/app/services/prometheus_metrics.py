from __future__ import annotations
from sqlalchemy.orm import Session
from apps.api.app.services.freshness import SourceFreshnessService

class PrometheusMetricsService:
    def render(self, db: Session) -> str:
        metrics = SourceFreshnessService().list_metrics(db)
        lines = [
            '# HELP dip_source_minutes_since_last_success Minutes since the last successful or partial-success source run',
            '# TYPE dip_source_minutes_since_last_success gauge',
            '# HELP dip_source_freshness_status Freshness status encoded as healthy=1 stale=0 never_run=-1',
            '# TYPE dip_source_freshness_status gauge',
            '# HELP dip_source_schedule_interval_minutes Configured schedule interval in minutes',
            '# TYPE dip_source_schedule_interval_minutes gauge',
            '# HELP dip_source_is_stale Whether the source is currently stale (1=true, 0=false)',
            '# TYPE dip_source_is_stale gauge',
            '# HELP dip_source_is_never_run Whether the source has never completed successfully (1=true, 0=false)',
            '# TYPE dip_source_is_never_run gauge',
        ]
        status_map = {'healthy': 1, 'stale': 0, 'never_run': -1}
        for item in metrics:
            labels = f'source_id="{item.source_id}",source_name="{item.name}",tier="{item.tier}"'
            minutes = item.minutes_since_last_success if item.minutes_since_last_success is not None else -1
            interval = item.interval_minutes if item.interval_minutes is not None else -1
            lines.append(f'dip_source_minutes_since_last_success{{{labels}}} {minutes}')
            lines.append(f'dip_source_freshness_status{{{labels},status="{item.freshness_status}"}} {status_map[item.freshness_status]}')
            lines.append(f'dip_source_schedule_interval_minutes{{{labels}}} {interval}')
            lines.append(f'dip_source_is_stale{{{labels}}} {1 if item.freshness_status == "stale" else 0}')
            lines.append(f'dip_source_is_never_run{{{labels}}} {1 if item.freshness_status == "never_run" else 0}')
        return '\n'.join(lines) + '\n'
