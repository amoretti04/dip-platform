# Release 2 Summary

## Completed
1. End-to-end ingestion pipeline from source card to extracted record.
2. Raw artifact persistence ahead of parsing.
3. HTML/PDF parser routing with confidence scoring.
4. Field-level provenance stored in extracted record payloads.
5. Connector run API and run-history listing.
6. Pipeline and parser tests.

## Assumptions
- Synchronous source execution is acceptable for the first Release 2 slice.
- Workbook-generated source cards are the default runtime config; curated parser overrides can be layered in later.
- PDF OCR fallback will be hardened in the next increment.

## Next backlog
- Celery-backed run orchestration.
- OCR integration.
- canonical proceeding taxonomy mapping.
- localized term mapping and translation pipeline.
- parser-health metrics and dead-letter flows.
