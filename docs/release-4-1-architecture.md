# Release 4.1 Architecture Note

## Goal
Add analyst-operable opportunity detail and alert workflows while moving scoring rules into a database-backed config object.

## Scope shipped
- database-backed scoring configuration via `AlertRule`
- opportunity detail API with signals and related records
- alert acknowledgment and dismissal tracked through analyst reviews
- UI controls for alert actions and simple threshold tuning

## Design choices
- Scoring configuration is stored in a single named rule object for easy evolution.
- Alert status is derived from the latest analyst review rather than a destructive state mutation.
- Opportunity detail reuses persisted explanation JSON to keep the score explainable.

## Known gaps
- No RBAC around scoring-rule edits yet.
- Alert deliveries are still system-wide rather than per-user.
- Threshold tuning is intentionally minimal in the UI.
