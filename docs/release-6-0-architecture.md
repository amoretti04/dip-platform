# Release 6.0 Architecture Note

## Goal
Turn the platform into a usable daily workflow surface with saved searches, watchlists, and analyst notes.

## Scope shipped
- persistent saved searches
- watchlists and watchlist items for companies/opportunities
- analyst notes via auditable review records
- API and UI workflow surfaces for daily analyst usage

## Design choices
- Saved searches are modeled separately from alerts so analysts can persist exploration state without delivery side effects.
- Watchlist items are explicit entity links rather than freeform text.
- Analyst notes reuse the existing review/audit entity family for traceability.

## Known gaps
- no per-user ownership yet
- no notification binding from saved searches to alerts yet
- watchlists do not yet support removal or reorder
