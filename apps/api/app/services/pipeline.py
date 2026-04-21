from __future__ import annotations
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.app.services.artifact_store import LocalArtifactStore
from apps.api.app.services.connector_factory import ConnectorFactory
from apps.api.app.services.dead_letter import DeadLetterService
from apps.api.app.services.entity_resolution import EntityResolutionService
from apps.api.app.services.source_cards import SourceCardRepository
from apps.api.app.services.opportunity_scoring import OpportunityScoringService
from apps.api.app.services.multilingual import MultilingualService
from apps.api.app.services.search_projection import SearchProjectionService
from packages.common.src.provenance import ProvenanceEnvelope
from packages.connectors.src.base import Cursor, RawPayload, SourceConnector
from packages.domain.src.models import ConnectorRun, DeadLetterItem, ExtractedRecord, RawArtifact, SourceReference
from packages.parsers.src.router import parse_payload

class PermanentPipelineError(RuntimeError):
    pass

@dataclass(slots=True)
class PipelineStats:
    run_id: str
    source_id: str
    fetched_payloads: int = 0
    extracted_records: int = 0
    deduped_records: int = 0
    dead_lettered: int = 0
    run_status: str = "running"

class IngestionPipelineService:
    def __init__(self, *, artifact_store: LocalArtifactStore | None = None, source_cards: SourceCardRepository | None = None, connector_factory: ConnectorFactory | None = None, dead_letter_service: DeadLetterService | None = None) -> None:
        self.artifact_store = artifact_store or LocalArtifactStore()
        self.source_cards = source_cards or SourceCardRepository()
        self.connector_factory = connector_factory or ConnectorFactory()
        self.dead_letter_service = dead_letter_service or DeadLetterService()
        self.entity_resolution_service = EntityResolutionService()
        self.opportunity_scoring_service = OpportunityScoringService()
        self.multilingual_service = MultilingualService()
        self.search_projection_service = SearchProjectionService(self.multilingual_service.search_index)

    def run_source(self, db: Session, source_id: str, connector: SourceConnector | None = None) -> PipelineStats:
        card = self.source_cards.load(source_id)
        if card.get("legal_review_status") == "blocked":
            raise PermanentPipelineError(f"Source {source_id} is blocked by legal review status")

        run = ConnectorRun(source_id=source_id, run_status="running")
        db.add(run)
        db.commit()
        db.refresh(run)
        stats = PipelineStats(run_id=run.id, source_id=source_id)
        connector = connector or self.connector_factory.build(card)

        try:
            for payload in connector.fetch(Cursor()):
                stats.fetched_payloads += 1
                storage_key = self._build_storage_key(source_id=source_id, source_url=payload.source_url, counter=stats.fetched_payloads, content_type=payload.content_type)
                try:
                    created = self._process_payload(db, run_id=run.id, card=card, payload=payload, ordinal=stats.fetched_payloads, storage_key=storage_key)
                    if created == "inserted":
                        stats.extracted_records += 1
                    else:
                        stats.deduped_records += 1
                    db.commit()
                except Exception as exc:
                    db.rollback()
                    self.dead_letter_service.enqueue(db, source_id=source_id, run_id=run.id, source_url=payload.source_url, storage_key=storage_key if Path(storage_key).exists() else None, failure_stage="payload_process", error_message=str(exc), payload_context={"content_type": payload.content_type, "stable_natural_key": payload.stable_natural_key}, retryable=False)
                    db.commit()
                    stats.dead_lettered += 1

            run = db.get(ConnectorRun, run.id)
            run.records_emitted = stats.extracted_records
            run.run_status = "partial_success" if stats.dead_lettered else "succeeded"
            run.finished_at = datetime.utcnow()
            stats.run_status = run.run_status
            db.commit()
            return stats
        except Exception as exc:
            db.rollback()
            run = db.get(ConnectorRun, run.id)
            run.run_status = "failed"
            run.error_message = str(exc)
            run.finished_at = datetime.utcnow()
            db.commit()
            raise

    def _process_payload(self, db: Session, *, run_id: str, card: dict, payload: RawPayload, ordinal: int, storage_key: str | None = None) -> str:
        source_id = card["source_id"]
        storage_key = storage_key or self._build_storage_key(source_id=source_id, source_url=payload.source_url, counter=ordinal, content_type=payload.content_type)
        if not self.artifact_store.exists(storage_key):
            self.artifact_store.put_bytes(source_id=source_id, filename=Path(storage_key).name, content=payload.content)
        raw_artifact = self._upsert_raw_artifact(db, source_id=source_id, source_url=payload.source_url, storage_key=storage_key, content_type=payload.content_type, raw_bytes=payload.content)
        parse_result = parse_payload(payload.content, payload.content_type, parser_config={**(card.get("parser") or {}), "keyword_pack": (card.get("keyword_pack") or {}).get("original", [])}, card_language=card.get("language"), source_url=payload.source_url)
        provenance = ProvenanceEnvelope.create(source_id=source_id, source_url=payload.source_url, stable_natural_key=payload.stable_natural_key, published_at_local=payload.published_at_local, raw_object_key=storage_key, raw_bytes=payload.content, parser_version=parse_result.parser_version, extractor_run_id=run_id, data_owner=card.get("owner", "team-ingest-core"), legal_basis=f"review_status:{card.get('legal_review_status', 'required')}")
        existing = db.scalar(select(ExtractedRecord).where(ExtractedRecord.record_uid == provenance.record_uid))
        status = "updated" if existing else "inserted"
        if existing:
            existing.source_url = payload.source_url
            existing.raw_artifact_id = raw_artifact.id
            existing.parser_version = parse_result.parser_version
            existing.extraction_status = "updated"
            existing.extraction_confidence = parse_result.confidence
            existing.original_language = parse_result.original_language
            existing.payload_json = parse_result.as_payload() | {"provenance": asdict(provenance)}
            record = existing
        else:
            record = ExtractedRecord(record_uid=provenance.record_uid, source_id=source_id, source_url=payload.source_url, raw_artifact_id=raw_artifact.id, parser_version=parse_result.parser_version, extraction_status="parsed", extraction_confidence=parse_result.confidence, original_language=parse_result.original_language, translated_english=None, payload_json=parse_result.as_payload() | {"provenance": asdict(provenance)})
            db.add(record)
            db.flush()

        self.multilingual_service.enrich_record(db, record)
        self.entity_resolution_service.resolve_extracted_record(db, record)
        self.opportunity_scoring_service.score_record(db, record)
        self.search_projection_service.project_record(db, record)

        existing_ref = db.scalar(select(SourceReference).where(SourceReference.record_uid == provenance.record_uid, SourceReference.raw_object_key == storage_key))
        if not existing_ref:
            db.add(SourceReference(record_uid=provenance.record_uid, source_id=source_id, source_url=payload.source_url, raw_object_key=storage_key, parser_version=parse_result.parser_version))
        return status

    def mark_task_failure_dead_letter(self, db: Session, *, source_id: str, run_id: str | None, error_message: str, attempts: int) -> DeadLetterItem:
        item = self.dead_letter_service.enqueue(db, source_id=source_id, run_id=run_id, source_url=None, storage_key=None, failure_stage="task_execution", error_message=error_message, payload_context={"attempts": attempts}, retryable=False)
        db.commit()
        return item

    def _build_filename(self, source_url: str, counter: int, content_type: str) -> str:
        suffix = ".pdf" if "pdf" in content_type else ".html"
        safe = source_url.replace("https://", "").replace("http://", "").replace("/", "_")[:80]
        return f"{counter:04d}_{safe}{suffix}"

    def _build_storage_key(self, *, source_id: str, source_url: str, counter: int, content_type: str) -> str:
        filename = self._build_filename(source_url, counter, content_type)
        return str(self.artifact_store.root / source_id / filename)

    def replay_dead_letter(self, db: Session, dead_letter_id: str) -> dict:
        item = db.get(DeadLetterItem, dead_letter_id)
        if item is None:
            raise PermanentPipelineError(f"Dead letter {dead_letter_id} not found")
        if item.status == "replayed":
            return {"dead_letter_id": dead_letter_id, "status": "already_replayed"}
        if not item.storage_key or not self.artifact_store.exists(item.storage_key):
            raise PermanentPipelineError(f"Dead letter {dead_letter_id} has no replayable artifact")
        card = self.source_cards.load(item.source_id)
        content = self.artifact_store.get_bytes(item.storage_key)
        payload = RawPayload(
            source_id=item.source_id,
            source_url=item.source_url or "unknown",
            content=content,
            content_type=(item.payload_context_json or {}).get("content_type", "application/octet-stream"),
            stable_natural_key=(item.payload_context_json or {}).get("stable_natural_key"),
        )
        result = self._process_payload(db, run_id=item.run_id or "dead-letter-replay", card=card, payload=payload, ordinal=9999, storage_key=item.storage_key)
        item.status = "replayed"
        db.commit()
        return {"dead_letter_id": dead_letter_id, "status": "replayed", "result": result}

    def _upsert_raw_artifact(self, db: Session, *, source_id: str, source_url: str, storage_key: str, content_type: str, raw_bytes: bytes) -> RawArtifact:
        import hashlib
        sha256 = hashlib.sha256(raw_bytes).hexdigest()
        existing = db.scalar(select(RawArtifact).where(RawArtifact.sha256 == sha256, RawArtifact.source_id == source_id))
        if existing:
            existing.storage_key = storage_key
            existing.source_url = source_url
            existing.content_type = content_type
            return existing
        artifact = RawArtifact(source_id=source_id, source_url=source_url, storage_key=storage_key, content_type=content_type, sha256=sha256)
        db.add(artifact)
        db.flush()
        return artifact
