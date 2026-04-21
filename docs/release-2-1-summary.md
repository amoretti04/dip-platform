# Release 2.1 Summary

## Completed
1. Worker task for source runs.
2. Retry/backoff with jitter.
3. Per-source locking.
4. Dead-letter queue model and API exposure.
5. Payload-level isolation inside a source run.
6. Tests for locking, API enqueueing, and dead-letter flow.

## Assumptions
- Redis is available in deployed worker environments for Celery and source locks.
- Payload-level dead-lettering is preferable to failing the whole source run on one malformed document.

## Next backlog
- dead-letter replay API
- scheduler fan-out from `SourceSchedule`
- source-specific queues for especially fragile Tier-1 sources
- worker metrics and Grafana dashboards
