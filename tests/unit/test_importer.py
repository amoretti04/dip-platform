from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, Source
from apps.api.app.services.source_importer import import_workbook

def test_importer_loads_workbook_and_writes_cards(tmp_path: Path):
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    session = Session()
    stats = import_workbook(session, "/mnt/data/Distressed_Investment_Sources_Implementation_Blueprint.xlsx", str(tmp_path / "source_cards"))
    assert stats.inserted > 100
    count = session.query(Source).count()
    assert count > 100
    first_card = list((tmp_path / "source_cards").glob("*.yaml"))
    assert first_card
