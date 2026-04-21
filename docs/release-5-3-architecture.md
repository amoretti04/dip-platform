# Release 5.3 Architecture Note

## Goal
Separate multilingual search projection from extracted-record storage and make indexing swap-ready.

## Scope shipped
- `SearchDocument` persistence model
- search projection service invoked during ingestion
- database search adapter querying projected search documents
- OpenSearch stub adapter supporting projection contract compatibility
- API and UI visibility into projected search documents and index versions

## Design choices
- Search documents are persisted separately so indexing shape can evolve independently from extraction storage.
- Search projection runs after multilingual enrichment and entity resolution so company/proceeding links are available.
- The OpenSearch adapter shares the same projection method contract even though query execution is not wired yet.

## Known gaps
- no real OpenSearch write/read path yet
- no backfill command for older extracted records yet
- relational search still handles query execution in v1
