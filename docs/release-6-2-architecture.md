# Release 6.2 Architecture Note

## Goal
Unify source operations with analyst workflow through source-health views and operational replay filters.

## Scope shipped
- run filtering by source and status
- dead-letter filtering by source, status, and failure stage
- stale-source detection
- source-health overview endpoint
- basic operations triage panel in the web app with rerun actions

## Design choices
- operational query logic is isolated in a service rather than embedded directly in route code.
- source-health overview combines last-run state, dead-letter backlog, and freshness into one row.
- rerun control stays tied to existing source-run endpoints instead of inventing a separate action path.

## Known gaps
- no bulk replay yet
- no operator annotations on failures yet
- no paging or sorting controls on operations views yet
