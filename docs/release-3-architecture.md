# Release 3 Architecture Note

## Goal
Start Release 3 with deterministic company/proceeding linkage and an analyst-reviewable merge queue.

## Scope shipped
- extracted records now link to `company_id` and `proceeding_id`
- entity-resolution service for exact and fuzzy company matching
- merge candidate queue for similar company names
- proceedings created from extracted distress signals
- API endpoints for companies, proceedings, merge candidates, and review decisions

## Design choices
- Exact name matching is deterministic and preferred.
- Fuzzy matching uses sequence similarity and creates a merge candidate instead of auto-merging.
- Proceedings are normalized from parser-emitted signal types while preserving the local label.

## Known gaps
- No probabilistic identifier matching yet.
- No explicit proceeding-event timeline materialization yet.
- Merge review UI is list-based and minimal.
