# Release 6.1 Architecture Note

## Goal
Add operational triage filtering and make saved searches execute structured filters rather than only free-text queries.

## Scope shipped
- company filtering by jurisdiction, name, and watchlist membership
- opportunity filtering by score, jurisdiction, proceeding type, and watchlist membership
- saved-search execution aware of structured filter scope
- basic UI controls for triage filters and saving filtered searches

## Design choices
- Triage query logic is isolated in a dedicated service rather than embedded in routes.
- Saved searches can now represent either generic text search or scoped structured filters.
- Watchlist membership can be used directly as a triage filter.

## Known gaps
- no pagination yet
- saved-search execution response is polymorphic rather than fully typed
- no richer boolean filter composition yet
