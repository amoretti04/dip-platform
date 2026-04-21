# Release 4 Architecture Note

## Goal
Introduce explainable rule-based opportunity detection on top of linked companies and proceedings.

## Scope shipped
- rule-based opportunity scoring service
- exclusion logic for residential, consumer, and NPL workflows
- opportunity and opportunity-signal persistence
- priority in-app alert generation
- opportunity and alert APIs
- opportunity inbox panel in the web app

## Design choices
- Scoring is deterministic and weight-based.
- Exclusions are applied before positive scoring.
- Score explanations are stored as structured JSON for API and UI reuse.
- High-priority alerts use a simple in-app delivery record for v1.

## Known gaps
- Alert deliveries are not yet user-targeted.
- Opportunity dedupe still keys on company/proceeding only.
- No configurable admin UI for weights yet.
