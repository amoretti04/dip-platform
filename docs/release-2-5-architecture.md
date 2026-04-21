# Release 2.5 Architecture Note

## Goal
Add operational alerting for stale Tier-1 sources, task-status polling in the web app, and a single local compose stack that includes observability.

## Scope shipped
- Prometheus rule file for Tier-1 stale and never-run alerts
- additional boolean freshness gauges for alerting
- task-status API endpoint backed by Celery result polling
- web UI task tracker with polling
- root docker-compose stack including api, worker, scheduler, web, redis, Prometheus, and Grafana

## Design choices
- Alert rules target boolean freshness gauges instead of overloading the encoded status metric.
- UI polling stays simple and only tracks recently enqueued tasks.
- Local compose keeps SQLite and shared raw-artifact volumes for fast operator demos.

## Known gaps
- No Alertmanager integration yet.
- Task polling is best-effort and not persisted across browser refreshes.
- Production deployment should move off shared SQLite.
