from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, Company, CompanyIdentifier, ExtractedRecord, ProceedingDocument, ProceedingEvent
from apps.api.app.services.entity_resolution import EntityResolutionService


def test_identifier_match_links_to_existing_company_and_creates_case_artifacts():
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    db = Session()
    company = Company(name='Acme GmbH', jurisdiction='DE')
    db.add(company)
    db.flush()
    db.add(CompanyIdentifier(company_id=company.id, scheme='vat', value='DE123456789'))
    db.flush()
    record = ExtractedRecord(
        record_uid='rid-1',
        source_id='s1',
        source_url='https://example.test/doc',
        raw_artifact_id='artifact-1',
        parser_version='v1',
        extraction_status='parsed',
        extraction_confidence=0.9,
        payload_json={'fields': {'title': 'Acme Insolvenz filing VAT DE123456789', 'signals': {'bankruptcy_filing': ['insolvenz']}}, 'text_preview': 'Acme Insolvenz filing VAT DE123456789'},
    )
    db.add(record)
    db.flush()
    result = EntityResolutionService().resolve_extracted_record(db, record)
    assert result.company_id == company.id
    assert db.query(ProceedingEvent).count() == 1
    assert db.query(ProceedingDocument).count() == 1
