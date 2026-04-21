# Release 2.4 Summary

## Completed
1. Prometheus scrape config.
2. Grafana datasource and dashboard provisioning.
3. Timezone-aware cron schedule evaluation.
4. Source-health actions in the web UI.
5. Test coverage for timezone-aware scheduling.

## Assumptions
- Source schedule timezones are valid IANA names when present.
- A 24-hour lookback window is sufficient for current cron cadences.

## Next backlog
- merge observability into the main docker-compose stack
- task status polling in the UI
- richer Grafana panels for dead-letter and run success rates
- alerting rules for stale Tier-1 sources
