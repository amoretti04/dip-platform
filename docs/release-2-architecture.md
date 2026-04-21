# Release 2 Architecture Note

## Goal
Implement the first real end-to-end connector run pipeline: source-card-driven fetch, raw artifact persistence, parser routing, extracted record persistence, and provenance linkage.

## Scope shipped
- `IngestionPipelineService` for single-source execution
- source card loader
- connector factory for Release 2 supported connector types
- raw artifact persistence before derivation
- parser routing for HTML and PDF with field-level provenance and confidence scoring
- extracted record dedupe by deterministic record UID
- source reference persistence
- API endpoint to trigger a source run and inspect run history

## Design choices
- **Source-card-driven parser execution**: parser route and keyword pack come from YAML source cards.
- **Raw-before-derived preserved**: every parse depends on a persisted raw artifact.
- **Deterministic dedupe**: `record_uid` stays keyed by source + natural key + publication timestamp.
- **Field-level provenance inside payload**: Release 2 stores provenance alongside parse output before introducing separate field lineage tables later.
- **Safe connector scope**: Release 2 only enables generic HTTP connectors end-to-end. Other connector kinds still require specialized source-specific implementations.

## Known gaps
- OCR fallback is currently represented as a placeholder path when PDFs have no extracted text.
- Source-specific selectors and parser overrides are structurally supported but not yet populated from curated cards.
- No distributed task orchestration yet for connector execution; API triggers synchronous runs.
