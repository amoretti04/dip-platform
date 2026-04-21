# Release 6.3 Architecture Note

## Goal
Move from passive operations visibility to active incident management and replay control.

## Scope shipped
- bulk dead-letter replay endpoint
- dead-letter drilldown endpoint
- source-incident entity with owner/status/notes
- source-incident API and basic UI controls

## Design choices
- incidents are modeled explicitly rather than hidden in freeform notes so ownership and status can evolve cleanly.
- dead-letter drilldown joins operational failure payloads with incident context.
- bulk replay reuses existing replay tasks rather than adding a separate replay subsystem.

## Known gaps
- no true bulk task status tracker yet
- incidents are not yet tied to RBAC users
- no SLA/escalation rules yet
