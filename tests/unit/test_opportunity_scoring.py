from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, Company, Proceeding, ExtractedRecord, Opportunity, OpportunitySignal, AlertDelivery
from apps.api.app.services.opportunity_scoring import OpportunityScoringService


def setup_db():
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    return Session()


def test_rule_based_opportunity_scoring_creates_opportunity_and_signals():
    db = setup_db()
    company = Company(name='Acme GmbH', jurisdiction='DE')
    db.add(company)
    db.flush()
    proceeding = Proceeding(company_id=company.id, local_label='bankruptcy_filing', normalized_type='insolvency')
    db.add(proceeding)
    db.flush()
    record = ExtractedRecord(record_uid='r1', source_id='s1', source_url='https://e/1', parser_version='v1', extraction_status='parsed', company_id=company.id, proceeding_id=proceeding.id, payload_json={'fields': {'title': 'Acme insolvency investor search', 'signals': {'bankruptcy_filing': ['x']}}, 'text_preview': 'going concern investor search'})
    db.add(record)
    db.flush()
    result = OpportunityScoringService().score_record(db, record)
    assert result.score >= 60
    assert db.query(Opportunity).count() == 1
    assert db.query(OpportunitySignal).count() == 1
    assert db.query(AlertDelivery).count() == 1


def test_exclusions_suppress_out_of_scope_opportunities():
    db = setup_db()
    record = ExtractedRecord(record_uid='r2', source_id='s1', source_url='https://e/2', parser_version='v1', extraction_status='parsed', payload_json={'fields': {'title': 'Residential foreclosure home sale', 'signals': {'asset_sale': ['x']}}, 'text_preview': 'residential asset auction'})
    db.add(record)
    db.flush()
    result = OpportunityScoringService().score_record(db, record)
    assert result.excluded is True
    opportunity = db.query(Opportunity).one()
    assert opportunity.explanation_json['excluded'] is True
