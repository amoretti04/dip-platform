# Release 3.1 Architecture Note

## Goal
Increase resolution quality with identifier-based matching, enrich aliases and identifiers, and start materializing case timelines.

## Scope shipped
- company matching by extracted identifiers before name matching
- alias enrichment for non-canonical observed names
- company-identifier persistence
- proceeding event and proceeding document linkage from extracted records
- merge review actions in the UI

## Design choices
- Identifiers win over fuzzy name similarity when present.
- Every proceeding gets at least one event and one linked document when source evidence exists.
- Merge review remains analyst-controlled even after identifier enrichment.

## Known gaps
- No multi-identifier confidence scoring yet.
- Proceeding detail pages are still list-based rather than dedicated views.
- Identifier extraction is regex-based and will need source-specific refinement.
