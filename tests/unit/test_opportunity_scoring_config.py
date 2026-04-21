from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, Company, Proceeding, ExtractedRecord, AlertDelivery
from apps.api.app.services.opportunity_scoring import OpportunityScoringService


def setup_db():
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    return Session()


def test_scoring_rule_is_configurable_from_database():
    db = setup_db()
    service = OpportunityScoringService()
    rule = service.get_or_create_scoring_rule(db)
    payload = dict(rule.rule_json)
    payload['priority_threshold'] = 90.0
    payload['signal_weights'] = dict(payload['signal_weights'])
    payload['signal_weights']['bankruptcy_filing'] = 10.0
    service.update_scoring_rule(db, payload)

    company = Company(name='Acme GmbH', jurisdiction='DE')
    db.add(company)
    db.flush()
    proceeding = Proceeding(company_id=company.id, local_label='bankruptcy_filing', normalized_type='insolvency')
    db.add(proceeding)
    db.flush()
    record = ExtractedRecord(record_uid='r1', source_id='s1', source_url='https://e/1', parser_version='v1', extraction_status='parsed', company_id=company.id, proceeding_id=proceeding.id, payload_json={'fields': {'title': 'Acme insolvency', 'signals': {'bankruptcy_filing': ['x']}}, 'text_preview': ''})
    db.add(record)
    db.flush()
    result = service.score_record(db, record)
    assert result.score == 25.0
    assert result.priority_alert_created is False


def test_alert_acknowledge_and_dismiss_statuses():
    db = setup_db()
    service = OpportunityScoringService()
    delivery = AlertDelivery(alert_rule_id=None, channel='in_app:test')
    db.add(delivery)
    db.flush()
    assert service.alert_status(db, delivery.id) == 'new'
    service.acknowledge_alert(db, delivery.id, 'acknowledged')
    assert service.alert_status(db, delivery.id) == 'acknowledged'
    service.acknowledge_alert(db, delivery.id, 'dismissed')
    assert service.alert_status(db, delivery.id) == 'dismissed'
