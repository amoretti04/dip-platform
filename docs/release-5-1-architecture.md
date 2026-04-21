# Release 5.1 Architecture Note

## Goal
Extend multilingual enrichment beyond raw extracted records and introduce a search abstraction boundary for future dedicated indexing.

## Scope shipped
- proceeding event synchronization with translated text
- proceeding document enrichment in detail responses with language, translation confidence, and provenance
- search-index abstraction package with database-backed implementation
- UI exposure of translation confidence and provenance

## Design choices
- Proceeding events inherit multilingual text from the linked extracted record.
- Proceeding documents stay lightweight in the domain model; multilingual detail is projected at the API layer.
- Search callers now target an abstraction rather than directly querying the database.

## Known gaps
- dedicated search backend not wired yet
- document-level translation persistence is still projection-based
- no ranking model beyond match location metadata
