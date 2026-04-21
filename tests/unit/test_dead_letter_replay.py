from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, DeadLetterItem, ExtractedRecord
from apps.api.app.services.artifact_store import LocalArtifactStore
from apps.api.app.services.pipeline import IngestionPipelineService
from apps.api.app.services.source_cards import SourceCardRepository

HTML = b"<html><head><title>Replay Notice</title></head><body>Bankruptcy administrator appointed for Replay GmbH</body></html>"


def test_replay_dead_letter_restores_record(tmp_path: Path):
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    db = Session()
    card_root = tmp_path / 'cards'
    card_root.mkdir()
    (card_root / 'test-source.yaml').write_text(
        """
source_id: test-source
name: Test Source
country: DE
language: de
tier: 1
category: Court
connector: http_scrape
base_url: https://example.test
parser:
  route: html
keyword_pack:
  original: [bankruptcy, administrator]
legal_review_status: approved
owner: team-ingest-core
""".strip(),
        encoding='utf-8'
    )
    artifact_store = LocalArtifactStore(str(tmp_path / 'raw'))
    storage_key = artifact_store.put_bytes(source_id='test-source', filename='notice.html', content=HTML)
    item = DeadLetterItem(source_id='test-source', run_id='run-1', source_url='https://example.test/1', storage_key=storage_key, failure_stage='payload_process', error_message='parse failed earlier', payload_context_json={'content_type': 'text/html', 'stable_natural_key': 'replay-1'}, retryable=0, status='queued')
    db.add(item)
    db.commit()
    service = IngestionPipelineService(artifact_store=artifact_store, source_cards=SourceCardRepository(str(card_root)))
    result = service.replay_dead_letter(db, item.id)
    assert result['status'] == 'replayed'
    assert db.query(ExtractedRecord).count() == 1
    assert db.get(DeadLetterItem, item.id).status == 'replayed'
