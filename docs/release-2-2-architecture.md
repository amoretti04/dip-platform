# Release 2.2 Architecture Note

## Goal
Add scheduler fan-out from `SourceSchedule`, dead-letter replay, and source-freshness metrics.

## Scope shipped
- due-source selection from `SourceSchedule.interval_minutes`
- Celery beat fan-out every 5 minutes
- API-triggerable fan-out
- dead-letter replay task and API endpoint
- freshness metrics endpoint derived from latest successful run versus interval/SLA

## Design choices
- Scheduler currently uses interval-based due detection from imported schedules.
- Freshness is computed on read rather than materialized.
- Dead-letter replay reuses the persisted raw artifact to preserve provenance and determinism.

## Known gaps
- Cron-expression schedules are still not executed.
- Freshness is read-model only and not yet pushed to Prometheus.
- Dead-letter replay does not yet batch or support filtered bulk replay.
