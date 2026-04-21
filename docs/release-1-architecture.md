# Release 1 Architecture Note

## Goal
Ship a provenance-first, workbook-driven Release 1 foundation that can ingest the uploaded source blueprint and stand up a source registry with versioned source cards.

## Scope shipped
- workbook importer from `Implementation Blueprint`
- `Source`, `SourceSchedule`, `SourceCardVersion`, `RawArtifact`, `ExtractedRecord`, `SourceReference`
- placeholders for all required PRD entities to keep the schema forward-compatible
- connector abstraction and HTTP reference connector
- parser router foundation
- FastAPI source registry API
- React operator UI for source registry + extracted records
- Docker compose stack for Postgres, Redis, OpenSearch, API, worker, scheduler, and web

## Design choices
- **Config-driven first**: source-specific detail is emitted into `source_cards/*.yaml`.
- **Idempotent import path**: repeated imports update existing sources and version source cards only when checksum changes.
- **Raw-before-derived**: explicit `RawArtifact` and `SourceReference` tables exist even before full connector execution.
- **Forward-compatible canonical schema**: all PRD-mandated entities are already present to avoid future migration churn.

## Known gaps for Release 2+
- Alembic migration automation is scaffold-only; tables are created directly in startup for local dev.
- OCR and translation are stubbed, not production-ready.
- Real connector execution is limited to generic HTTP fetches; source-specific selectors are card-driven but not yet executed per source.
