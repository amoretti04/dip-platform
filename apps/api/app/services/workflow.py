from __future__ import annotations
from sqlalchemy import select
from sqlalchemy.orm import Session
from packages.domain.src.models import AnalystReview, Company, Opportunity, SavedSearch, Watchlist, WatchlistItem

class WorkflowService:
    def create_saved_search(self, db: Session, name: str, query: str, filters_json: dict | None = None) -> SavedSearch:
        saved = SavedSearch(name=name, query=query, filters_json=filters_json or {})
        db.add(saved)
        db.flush()
        return saved

    def create_watchlist(self, db: Session, name: str) -> Watchlist:
        watchlist = Watchlist(name=name)
        db.add(watchlist)
        db.flush()
        return watchlist

    def add_watchlist_item(self, db: Session, watchlist_id: str, entity_type: str, entity_id: str, tag: str | None = None) -> WatchlistItem:
        watchlist = db.get(Watchlist, watchlist_id)
        if watchlist is None:
            raise ValueError('watchlist not found')
        if entity_type == 'company' and db.get(Company, entity_id) is None:
            raise ValueError('company not found')
        if entity_type == 'opportunity' and db.get(Opportunity, entity_id) is None:
            raise ValueError('opportunity not found')
        existing = db.scalar(select(WatchlistItem).where(WatchlistItem.watchlist_id == watchlist_id, WatchlistItem.entity_type == entity_type, WatchlistItem.entity_id == entity_id))
        if existing is not None:
            if tag:
                existing.tag = tag
            return existing
        item = WatchlistItem(watchlist_id=watchlist_id, entity_type=entity_type, entity_id=entity_id, tag=tag)
        db.add(item)
        db.flush()
        return item

    def add_note(self, db: Session, target_type: str, target_id: str, notes: str, decision: str = 'noted') -> AnalystReview:
        review = AnalystReview(target_type=target_type, target_id=target_id, decision=decision, notes=notes)
        db.add(review)
        db.flush()
        return review
