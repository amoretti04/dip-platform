from __future__ import annotations
from sqlalchemy.orm import Session
from packages.domain.src.models import ExtractedRecord, SearchDocument
from packages.search.src.index import DatabaseSearchIndex, SearchIndex

class SearchProjectionService:
    def __init__(self, search_index: SearchIndex | None = None) -> None:
        self.search_index = search_index or DatabaseSearchIndex()

    def project_record(self, db: Session, record: ExtractedRecord) -> SearchDocument:
        return self.search_index.index_record(db, record)
