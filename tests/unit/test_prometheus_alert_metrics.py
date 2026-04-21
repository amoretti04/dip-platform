from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, ConnectorRun, Source, SourceSchedule
from apps.api.app.services.prometheus_metrics import PrometheusMetricsService


def test_prometheus_metrics_render_stale_boolean_gauges():
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    db = Session()
    source = Source(source_id='m2', name='Tier1 Source', website_url='https://x.test', category='Court', country='DE', language='de', tier=1, connector_type='http_scrape', parser_method='html', legal_review_status='approved')
    db.add(source)
    db.flush()
    db.add(SourceSchedule(source_id_fk=source.id, interval_minutes=30, sla_hours=1, timezone='UTC'))
    db.add(ConnectorRun(source_id='m2', run_status='succeeded', finished_at=datetime.utcnow() - timedelta(minutes=90)))
    db.commit()
    rendered = PrometheusMetricsService().render(db)
    assert 'dip_source_is_stale' in rendered
    assert 'dip_source_is_never_run' in rendered
