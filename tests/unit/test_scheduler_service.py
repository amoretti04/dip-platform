from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, ConnectorRun, Source, SourceSchedule
from apps.api.app.services.scheduler import SourceSchedulerService


def test_due_sources_respects_interval():
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    db = Session()
    source = Source(source_id='s1', name='Source 1', website_url='https://x.test', category='Court', country='DE', language='de', tier=1, connector_type='http_scrape', parser_method='html', legal_review_status='approved')
    db.add(source)
    db.flush()
    db.add(SourceSchedule(source_id_fk=source.id, interval_minutes=30, sla_hours=2, timezone='UTC'))
    db.add(ConnectorRun(source_id='s1', run_status='succeeded', finished_at=datetime.utcnow()-timedelta(minutes=45)))
    db.commit()
    due = SourceSchedulerService().get_due_sources(db, now=datetime.utcnow())
    assert len(due) == 1
    assert due[0].source_id == 's1'
