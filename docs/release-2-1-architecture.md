# Release 2.1 Architecture Note

## Goal
Move source execution out of the synchronous API path and into the worker layer with retry/backoff, per-source isolation, and a dead-letter queue.

## Scope shipped
- Celery worker task for source execution
- automatic retry with backoff and jitter
- source-level lock to prevent concurrent runs for the same source
- payload-level dead-letter handling inside the pipeline
- task-level dead-letter handling after retry exhaustion
- API endpoint changed from direct execution to enqueue semantics

## Design choices
- **Per-source isolation via lock**: only one run per source may execute at a time, preventing duplicate pressure on fragile public sources.
- **Payload failure isolation**: bad documents go to dead-letter while the rest of the source run continues.
- **Task failure isolation**: connector-level or transport-level failures retry automatically and are dead-lettered only after exhaustion.
- **Operationally transparent**: dead-letter items are queryable through the API.

## Known gaps
- No replay endpoint yet for dead-letter items.
- Source-specific queue routing is not yet enabled; isolation is enforced by locking rather than dedicated queues.
- Scheduler still lacks automatic fan-out from `SourceSchedule`.
