from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, Company, Opportunity
from apps.api.app.services.workflow import WorkflowService


def setup_db():
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    return Session()


def test_saved_search_watchlist_and_notes_workflow():
    db = setup_db()
    company = Company(name='Acme GmbH', jurisdiction='DE')
    opportunity = Opportunity(score=82.0)
    db.add_all([company, opportunity])
    db.flush()
    service = WorkflowService()
    saved = service.create_saved_search(db, 'German insolvency', 'insolvency')
    watchlist = service.create_watchlist(db, 'Priority cases')
    item_company = service.add_watchlist_item(db, watchlist.id, 'company', company.id, 'core')
    item_opportunity = service.add_watchlist_item(db, watchlist.id, 'opportunity', opportunity.id, 'hot')
    note = service.add_note(db, 'company', company.id, 'Needs analyst review')
    db.commit()
    assert saved.id is not None
    assert item_company.tag == 'core'
    assert item_opportunity.tag == 'hot'
    assert note.notes == 'Needs analyst review'
