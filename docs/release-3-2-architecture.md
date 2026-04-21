# Release 3.2 Architecture Note

## Goal
Add analyst-controlled merge and split overrides plus basic detail views for linked entities.

## Scope shipped
- identifier-aware merge scoring stored in merge-candidate rationale
- company detail API with aliases, identifiers, and proceedings
- proceeding detail API with events and documents
- explicit merge-apply and record-unlink override actions
- UI detail panels for selected companies and proceedings

## Design choices
- Merge-candidate scores combine fuzzy name similarity with identifier overlap.
- Analyst overrides create review records instead of mutating silently.
- Detail views are implemented as focused read APIs and lightweight in-page panels rather than a full router rewrite.

## Known gaps
- No many-to-one merge wizard yet.
- No split flow for proceeding reassignment beyond unlinking the extracted record.
- No pagination on detail sublists yet.
