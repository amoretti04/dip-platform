from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, DeadLetterItem
from apps.api.app.services.incidents import IncidentService


def setup_db():
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    return Session()


def test_incident_creation_update_and_dead_letter_detail():
    db = setup_db()
    dead = DeadLetterItem(source_id='de-test', failure_stage='extract', error_message='bad pdf', status='pending', retryable=1)
    db.add(dead)
    db.flush()
    svc = IncidentService()
    incident = svc.create_or_update_incident(db, source_id='de-test', dead_letter_id=dead.id, owner='ops@dip', status='open', notes='Investigating parser failure')
    incident = svc.create_or_update_incident(db, source_id='de-test', dead_letter_id=dead.id, owner='owner2@dip', status='in_progress', notes='Replayed once')
    db.commit()
    detail = svc.dead_letter_detail(db, dead.id)
    assert incident.owner == 'owner2@dip'
    assert detail['incident'].status == 'in_progress'
