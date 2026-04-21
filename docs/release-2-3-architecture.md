# Release 2.3 Architecture Note

## Goal
Add cron-expression schedule support, Prometheus-exportable source-health metrics, and a basic source health dashboard in the web app.

## Scope shipped
- cron-expression due evaluation in the scheduler service
- Prometheus text endpoint for source freshness metrics
- source health dashboard panel in the React app

## Design choices
- Cron support is intentionally narrow and supports common five-field expressions used by imported source schedules.
- Prometheus output is generated from the same freshness read model used by the API.
- The web dashboard is operator-first and shows freshness, lag, and dead-letter counts without adding workflow complexity.

## Known gaps
- Cron timezone handling still assumes UTC semantics.
- Metrics are exported but not yet scraped by bundled Prometheus config.
- Dashboard is read-only and does not yet expose replay or rerun actions.
