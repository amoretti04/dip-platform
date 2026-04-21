# Release 2.3 Summary

## Completed
1. Cron-expression support in due-source selection.
2. Prometheus metrics export for source freshness.
3. Basic source health dashboard in the web app.
4. Tests for cron scheduling and Prometheus rendering.

## Assumptions
- Five-field cron expressions are sufficient for current source cards.
- UTC evaluation is acceptable for this increment.

## Next backlog
- Prometheus scrape config and Grafana dashboard provisioning
- timezone-aware cron evaluation
- source-health actions in the UI
- dead-letter replay from the dashboard
