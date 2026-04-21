# Release 2.2 Summary

## Completed
1. Scheduler fan-out from `SourceSchedule`.
2. Dead-letter replay from persisted artifacts.
3. Source-freshness metrics API.
4. Tests for due-source selection, replay, and fan-out API.

## Assumptions
- Imported `interval_minutes` is the primary scheduler primitive for now.
- Replay should reuse the original artifact path instead of refetching.

## Next backlog
- cron schedule support
- freshness Prometheus export
- bulk dead-letter replay and operator controls
- source-health dashboard UI
