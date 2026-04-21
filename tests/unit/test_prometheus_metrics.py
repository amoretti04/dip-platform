from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, ConnectorRun, Source, SourceSchedule
from apps.api.app.services.prometheus_metrics import PrometheusMetricsService


def test_prometheus_metrics_render_contains_freshness_gauges():
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    db = Session()
    source = Source(source_id='m1', name='Metric Source', website_url='https://x.test', category='Court', country='DE', language='de', tier=1, connector_type='http_scrape', parser_method='html', legal_review_status='approved')
    db.add(source)
    db.flush()
    db.add(SourceSchedule(source_id_fk=source.id, interval_minutes=30, sla_hours=2, timezone='UTC'))
    db.add(ConnectorRun(source_id='m1', run_status='succeeded', finished_at=datetime.utcnow() - timedelta(minutes=20)))
    db.commit()
    rendered = PrometheusMetricsService().render(db)
    assert 'dip_source_minutes_since_last_success' in rendered
    assert 'source_id="m1"' in rendered
    assert 'dip_source_freshness_status' in rendered
