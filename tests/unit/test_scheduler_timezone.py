from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, ConnectorRun, Source, SourceSchedule
from apps.api.app.services.scheduler import SourceSchedulerService


def test_cron_schedule_respects_timezone():
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    db = Session()
    source = Source(source_id='tz-source', name='TZ Source', website_url='https://x.test', category='Court', country='FR', language='fr', tier=1, connector_type='http_scrape', parser_method='html', legal_review_status='approved')
    db.add(source)
    db.flush()
    db.add(SourceSchedule(source_id_fk=source.id, cron_expression='0 9 * * *', timezone='Europe/Paris', sla_hours=1))
    db.add(ConnectorRun(source_id='tz-source', run_status='succeeded', finished_at=datetime(2025, 1, 1, 7, 30)))
    db.commit()
    due = SourceSchedulerService().get_due_sources(db, now=datetime(2025, 1, 1, 8, 5))
    assert len(due) == 1
    assert due[0].source_id == 'tz-source'
