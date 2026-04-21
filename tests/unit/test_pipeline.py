from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, DeadLetterItem, ExtractedRecord, RawArtifact, SourceReference
from packages.connectors.src.base import RawPayload
from packages.connectors.src.mock_connector import MockPayloadConnector
from apps.api.app.services.pipeline import IngestionPipelineService
from apps.api.app.services.source_cards import SourceCardRepository
from apps.api.app.services.artifact_store import LocalArtifactStore

HTML = b"<html><head><title>Insolvency notice</title></head><body>Bankruptcy administrator appointed for Example GmbH</body></html>"
BROKEN_PDF = b"%PDF-1.4 broken-not-really-a-pdf"

def _card(tmp_path: Path, route: str) -> Path:
    card_root = tmp_path / "cards"
    card_root.mkdir(exist_ok=True)
    (card_root / "test-source.yaml").write_text(f"""
source_id: test-source
name: Test Source
country: DE
language: de
tier: 1
category: Court
connector: http_scrape
base_url: https://example.test
parser:
  route: {route}
keyword_pack:
  original: [insolvency, bankruptcy, administrator]
legal_review_status: approved
owner: team-ingest-core
""", encoding="utf-8")
    return card_root

def test_pipeline_persists_artifact_and_extracted_record(tmp_path: Path):
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    db = Session()
    card_root = _card(tmp_path, 'html')
    connector = MockPayloadConnector(source_id="test-source", payloads=[RawPayload(source_id="test-source", source_url="https://example.test/notices/1", content=HTML, content_type="text/html", stable_natural_key="notice-1")])
    service = IngestionPipelineService(artifact_store=LocalArtifactStore(str(tmp_path / "raw")), source_cards=SourceCardRepository(str(card_root)))
    stats = service.run_source(db, "test-source", connector=connector)
    assert stats.extracted_records == 1
    assert stats.dead_lettered == 0
    assert db.query(RawArtifact).count() == 1
    assert db.query(ExtractedRecord).count() == 1
    assert db.query(SourceReference).count() == 1
    record = db.query(ExtractedRecord).one()
    assert record.payload_json["fields"]["signals"]
    assert Path(db.query(RawArtifact).one().storage_key).exists()

def test_pipeline_sends_failed_payload_to_dead_letter(tmp_path: Path):
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    db = Session()
    card_root = _card(tmp_path, 'pdf')
    connector = MockPayloadConnector(source_id="test-source", payloads=[RawPayload(source_id="test-source", source_url="https://example.test/notices/bad", content=BROKEN_PDF, content_type="application/pdf", stable_natural_key="bad-pdf")])
    service = IngestionPipelineService(artifact_store=LocalArtifactStore(str(tmp_path / "raw")), source_cards=SourceCardRepository(str(card_root)))
    stats = service.run_source(db, "test-source", connector=connector)
    assert stats.dead_lettered == 1
    assert db.query(DeadLetterItem).count() == 1
    assert db.query(ExtractedRecord).count() == 0
