from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, Company, ExtractedRecord, MergeCandidate
from apps.api.app.services.entity_resolution import EntityResolutionService


def make_record(record_uid: str, title: str, signals: dict):
    return ExtractedRecord(
        record_uid=record_uid,
        source_id='s1',
        source_url='https://example.test/1',
        parser_version='v1',
        extraction_status='parsed',
        extraction_confidence=0.9,
        payload_json={'fields': {'title': title, 'signals': signals}, 'text_preview': title},
    )


def test_entity_resolution_creates_company_and_proceeding():
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    db = Session()
    record = make_record('r1', 'Acme GmbH - Insolvenz filing', {'bankruptcy_filing': ['insolvenz']})
    db.add(record)
    db.flush()
    result = EntityResolutionService().resolve_extracted_record(db, record)
    assert result.company_id is not None
    assert result.proceeding_id is not None


def test_entity_resolution_creates_merge_candidate_for_similar_company():
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    db = Session()
    db.add(Company(name='Acme GmbH', jurisdiction='DE'))
    db.flush()
    record = make_record('r2', 'Acme GMBH.', {'bankruptcy_filing': ['insolvenz']})
    db.add(record)
    db.flush()
    result = EntityResolutionService().resolve_extracted_record(db, record)
    assert result.merge_candidate_id is None
    record2 = make_record('r3', 'Acmee GmbH', {'bankruptcy_filing': ['insolvenz']})
    db.add(record2)
    db.flush()
    result2 = EntityResolutionService().resolve_extracted_record(db, record2)
    assert result2.merge_candidate_id is not None
    assert db.query(MergeCandidate).count() == 1
