from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, Company, Opportunity, Proceeding, SavedSearch, Watchlist, WatchlistItem
from apps.api.app.services.triage import TriageService


def setup_db():
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    return Session()


def test_opportunity_and_company_filters_and_saved_search_scope():
    db = setup_db()
    company_de = Company(name='Acme GmbH', jurisdiction='DE')
    company_fr = Company(name='Bonjour SAS', jurisdiction='FR')
    db.add_all([company_de, company_fr])
    db.flush()
    proceeding = Proceeding(company_id=company_de.id, jurisdiction='DE', normalized_type='insolvency')
    db.add(proceeding)
    db.flush()
    opp_de = Opportunity(company_id=company_de.id, proceeding_id=proceeding.id, score=85.0)
    opp_fr = Opportunity(company_id=company_fr.id, score=40.0)
    db.add_all([opp_de, opp_fr])
    watchlist = Watchlist(name='Focus')
    db.add(watchlist)
    db.flush()
    db.add(WatchlistItem(watchlist_id=watchlist.id, entity_type='company', entity_id=company_de.id, tag='priority'))
    db.add(WatchlistItem(watchlist_id=watchlist.id, entity_type='opportunity', entity_id=opp_de.id, tag='priority'))
    saved = SavedSearch(name='DE hot insolvency', query='', filters_json={'scope': 'opportunities', 'min_score': 80, 'jurisdiction': 'DE', 'normalized_type': 'insolvency', 'watchlist_id': watchlist.id})
    db.add(saved)
    db.commit()

    service = TriageService()
    companies = service.filter_companies(db, jurisdiction='DE', watchlist_id=watchlist.id)
    opportunities = service.filter_opportunities(db, min_score=80, jurisdiction='DE', normalized_type='insolvency', watchlist_id=watchlist.id)
    saved_rows = service.run_saved_search(db, saved.id)

    assert [c.name for c in companies] == ['Acme GmbH']
    assert [o.id for o in opportunities] == [opp_de.id]
    assert [o.id for o in saved_rows] == [opp_de.id]
