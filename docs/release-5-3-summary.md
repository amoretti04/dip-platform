# Release 5.3 Summary

## Completed
1. Persistent multilingual search documents.
2. Search projection pipeline step during ingestion.
3. Database search now queries projected documents instead of extracted-record payloads.
4. Swap-ready indexing contract compatible with a future OpenSearch adapter.

## Assumptions
- one search document per extracted record is sufficient for the first indexing model.
- projection during ingestion is acceptable before adding a separate reindex worker.

## Next backlog
- historical reindex/backfill command
- real OpenSearch index writer and query adapter
- richer analyzer settings and field boosting
