# Distressed Investment Intelligence Platform (DIP)

Production-oriented foundation for a Pan-European distressed-investment intelligence platform.

Implemented so far:

- Release 1: workbook-driven source registry, source cards, API/UI foundation
- Release 2: first end-to-end connector run pipeline with raw artifact persistence and parser routing
- Release 2.1: worker-layer execution with retry/backoff, per-source locking, and dead-letter handling

## Quick start

```bash
cp .env.example .env
python scripts/import_blueprint.py
uvicorn apps.api.app.main:app --reload
celery -A apps.worker.app.celery_app:celery_app worker -l INFO
```

## Key endpoints

- `POST /api/v1/sources/{source_id}/run` — enqueue a source run on the worker
- `GET /api/v1/runs` — recent connector runs
- `GET /api/v1/dead-letter` — failed payloads and task failures
- `GET /api/v1/extracted-records` — recent extracted records
