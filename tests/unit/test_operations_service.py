from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, ConnectorRun, DeadLetterItem, Source
from apps.api.app.services.operations import OperationsService


def setup_db():
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    return Session()


def test_operations_filters_and_stale_source_overview():
    db = setup_db()
    source = Source(source_id='de-test', name='DE Gazette', website_url='https://example.com', country='DE', language='de', tier=1, category='gazette', connector_type='http', parser_method='html', schedule_sla='hourly', legal_review_status='approved')
    db.add(source)
    db.flush()
    old_success = ConnectorRun(source_id='de-test', run_status='success', records_emitted=1)
    old_success.created_at = datetime.utcnow() - timedelta(hours=30)
    failed = ConnectorRun(source_id='de-test', run_status='failed', records_emitted=0, error_message='boom')
    db.add_all([old_success, failed])
    dead = DeadLetterItem(source_id='de-test', failure_stage='extract', error_message='bad pdf', status='pending', retryable=1)
    db.add(dead)
    db.commit()

    ops = OperationsService()
    assert len(ops.filter_runs(db, run_status='failed')) == 1
    assert len(ops.filter_dead_letters(db, status='pending', failure_stage='extract')) == 1
    stale = ops.stale_sources(db, overdue_hours=24)
    overview = ops.source_health_overview(db, overdue_hours=24)
    assert stale[0]['status'] == 'stale'
    assert overview[0]['pending_dead_letters'] == 1
