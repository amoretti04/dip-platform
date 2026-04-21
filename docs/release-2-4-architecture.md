# Release 2.4 Architecture Note

## Goal
Add observability wiring for Prometheus and Grafana, timezone-aware cron evaluation, and operator actions in the source health dashboard.

## Scope shipped
- Prometheus scrape configuration for the API metrics endpoint
- Grafana datasource and source-health dashboard provisioning
- timezone-aware cron due evaluation using `SourceSchedule.timezone`
- UI actions for rerun, fan-out, refresh, and dead-letter replay

## Design choices
- Timezone-aware cron evaluation converts the UTC scheduler clock into local schedule time and compares back in UTC.
- Grafana provisioning is file-based so local environments can boot a dashboard without manual clicks.
- Source-health actions stay thin and call existing enqueue endpoints rather than introducing new orchestration paths.

## Known gaps
- Observability stack compose file is separate from the main app compose flow.
- UI actions are optimistic and do not yet display task completion state.
- Cron support still uses a bounded backward search window of 24 hours.
