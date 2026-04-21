from __future__ import annotations
from sqlalchemy import Select, exists, func, select
from sqlalchemy.orm import Session
from packages.domain.src.models import Company, Opportunity, Proceeding, SavedSearch, WatchlistItem

class TriageService:
    def filter_companies(self, db: Session, *, jurisdiction: str | None = None, name_q: str | None = None, watchlist_id: str | None = None, limit: int = 200):
        stmt: Select = select(Company)
        if jurisdiction:
            stmt = stmt.where(Company.jurisdiction == jurisdiction)
        if name_q:
            stmt = stmt.where(Company.name.ilike(f'%{name_q}%'))
        if watchlist_id:
            stmt = stmt.where(exists(select(WatchlistItem.id).where(WatchlistItem.watchlist_id == watchlist_id, WatchlistItem.entity_type == 'company', WatchlistItem.entity_id == Company.id)))
        return list(db.scalars(stmt.order_by(Company.created_at.desc()).limit(limit)))

    def filter_opportunities(self, db: Session, *, min_score: float | None = None, jurisdiction: str | None = None, normalized_type: str | None = None, watchlist_id: str | None = None, limit: int = 200):
        stmt: Select = select(Opportunity).join(Proceeding, Proceeding.id == Opportunity.proceeding_id, isouter=True).join(Company, Company.id == Opportunity.company_id, isouter=True)
        if min_score is not None:
            stmt = stmt.where(Opportunity.score >= min_score)
        if jurisdiction:
            stmt = stmt.where(func.coalesce(Proceeding.jurisdiction, Company.jurisdiction) == jurisdiction)
        if normalized_type:
            stmt = stmt.where(Proceeding.normalized_type == normalized_type)
        if watchlist_id:
            stmt = stmt.where(exists(select(WatchlistItem.id).where(WatchlistItem.watchlist_id == watchlist_id, WatchlistItem.entity_type == 'opportunity', WatchlistItem.entity_id == Opportunity.id)))
        return list(db.scalars(stmt.order_by(Opportunity.score.desc().nullslast(), Opportunity.created_at.desc()).limit(limit)))

    def run_saved_search(self, db: Session, saved_search_id: str):
        saved = db.get(SavedSearch, saved_search_id)
        if saved is None:
            raise ValueError('saved search not found')
        filters = saved.filters_json or {}
        if filters.get('scope') == 'companies':
            return self.filter_companies(db, jurisdiction=filters.get('jurisdiction'), name_q=saved.query, watchlist_id=filters.get('watchlist_id'))
        if filters.get('scope') == 'opportunities':
            return self.filter_opportunities(db, min_score=filters.get('min_score'), jurisdiction=filters.get('jurisdiction'), normalized_type=filters.get('normalized_type'), watchlist_id=filters.get('watchlist_id'))
        return None
