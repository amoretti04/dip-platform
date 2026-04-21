# Release 1 Summary

## Completed
1. Monorepo scaffold aligned to target structure.
2. Database domain model for required DIP entities.
3. Workbook importer using uploaded implementation blueprint.
4. Source-card generation with versioning and checksum diffing.
5. FastAPI endpoints for source registry and extracted records.
6. React source registry/extracted record screens.
7. Worker/scheduler foundations with Celery.
8. Docker local stack.
9. Unit and integration tests.

## Assumptions
- Workbook `Implementation Blueprint` is authoritative over `Distressed Sources` for import.
- `Language` values are normalized to lowercase ISO-like strings where possible.
- Legal review defaults to `required` unless notes explicitly imply pending or blocked.
- Schedule parsing currently extracts coarse interval/SLA values from free text.

## Next-release backlog
- Alembic revision generation and migration runner.
- Source-specific fetch plans from source cards.
- Raw artifact persistence in connector pipeline.
- Field-level provenance.
- OCR fallback and parser confidence.
- Canonical proceeding taxonomy table.
