# Requirements Traceability

This repository maps directly to the uploaded PRD and workbook:

- Workbook-driven importer and source cards: `apps/api/app/services/source_importer.py`
- Provenance envelope utility: `packages/common/src/provenance.py`
- Canonical model: `packages/domain/src/models.py`
- Scheduler and worker foundations: `apps/worker`, `apps/scheduler`
- Connector abstraction: `packages/connectors/src/base.py`
- Basic extraction router: `packages/parsers/src/router.py`

The PRD requires provenance, multilingual support, config-driven sources, and tiered SLAs. Release 1 covers the schema and code foundations for each of these. The PRD also requires hundreds of sources and strong tiered coverage; the workbook importer makes this operationally maintainable by storing source records and YAML cards generated from the uploaded blueprint.
