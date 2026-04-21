from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, Company, CompanyIdentifier, ExtractedRecord, MergeCandidate
from apps.api.app.services.entity_resolution import EntityResolutionService


def setup_db():
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    return Session()


def test_merge_candidate_score_includes_identifier_overlap():
    db = setup_db()
    company = Company(name='Acme Group GmbH', jurisdiction='DE')
    db.add(company)
    db.flush()
    db.add(CompanyIdentifier(company_id=company.id, scheme='registry', value='HRB12345'))
    service = EntityResolutionService()
    candidate, score, components = service._find_similar_company(db, 'Acmee Group GmbH', [('registry', 'HRB12345')])
    assert candidate is not None
    assert score > 0.82
    assert components['identifier_overlap'] == 1


def test_apply_merge_candidate_and_unlink_record():
    db = setup_db()
    company = Company(name='Acme GmbH', jurisdiction='DE')
    db.add(company)
    db.flush()
    record = ExtractedRecord(record_uid='r2', source_id='s1', source_url='https://e/2', parser_version='v1', extraction_status='parsed', payload_json={'fields': {'title': 'Acmee GmbH', 'signals': {'bankruptcy_filing': ['x']}}, 'text_preview': 'Acmee GmbH'})
    db.add(record)
    db.flush()
    service = EntityResolutionService()
    result = service.resolve_extracted_record(db, record)
    assert result.merge_candidate_id is not None
    applied = service.apply_merge_candidate(db, result.merge_candidate_id)
    assert applied.status == 'applied'
    assert record.company_id == company.id
    service.unlink_record(db, record.id)
    assert record.company_id is None
