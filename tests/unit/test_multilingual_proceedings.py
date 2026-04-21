from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, ExtractedRecord, Proceeding, ProceedingEvent, ProceedingDocument, RawArtifact
from apps.api.app.services.multilingual import MultilingualService


def setup_db():
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    return Session()


def test_multilingual_enrichment_syncs_proceeding_event_and_document():
    db = setup_db()
    proceeding = Proceeding(local_label='Insolvenzverfahren', normalized_type='insolvency')
    db.add(proceeding)
    db.flush()
    artifact = RawArtifact(source_id='s1', source_url='https://e/1', storage_key='obj-1', content_type='text/html', sha256='abc')
    db.add(artifact)
    db.flush()
    record = ExtractedRecord(record_uid='r1', source_id='s1', source_url='https://e/1', raw_artifact_id=artifact.id, parser_version='v1', extraction_status='parsed', proceeding_id=proceeding.id, payload_json={'fields': {'title': 'Insolvenzverfahren Acme GmbH'}, 'text_preview': 'Gericht ordnet Investorensuche an'})
    db.add(record)
    db.flush()
    MultilingualService().enrich_record(db, record)
    assert db.query(ProceedingEvent).count() == 1
    assert db.query(ProceedingDocument).count() == 1
    event = db.query(ProceedingEvent).one()
    assert event.description_en is not None
