from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from packages.domain.src.models import ExtractedRecord, SearchDocument

@dataclass(slots=True)
class SearchResult:
    record: ExtractedRecord
    matched_on: str
    search_document: SearchDocument | None = None

class SearchIndex:
    adapter_name = 'base'
    index_version = 'v1'

    def index_record(self, db: Session, record: ExtractedRecord) -> SearchDocument:
        raise NotImplementedError

    def search_records(self, db: Session, query: str, limit: int = 50) -> list[SearchResult]:
        raise NotImplementedError

class DatabaseSearchIndex(SearchIndex):
    adapter_name = 'database'
    index_version = 'db-search-v1'

    def index_record(self, db: Session, record: ExtractedRecord) -> SearchDocument:
        payload = record.payload_json or {}
        multi = payload.get('multilingual') or {}
        existing = db.scalar(select(SearchDocument).where(SearchDocument.extracted_record_id == record.id))
        doc = existing or SearchDocument(extracted_record_id=record.id, source_id=record.source_id)
        doc.source_id = record.source_id
        doc.company_id = record.company_id
        doc.proceeding_id = record.proceeding_id
        doc.original_language = record.original_language
        doc.original_text = multi.get('original_text')
        doc.translated_english = record.translated_english
        doc.normalized_terms_json = multi.get('normalized_terms') or []
        doc.provenance_json = {'translation_provenance': multi.get('translation_provenance'), 'record_uid': record.record_uid}
        doc.indexed_at = datetime.utcnow()
        doc.index_version = self.index_version
        if existing is None:
            db.add(doc)
            db.flush()
        return doc

    def search_records(self, db: Session, query: str, limit: int = 50) -> list[SearchResult]:
        pattern = f'%{query.lower()}%'
        stmt = (
            select(SearchDocument, ExtractedRecord)
            .join(ExtractedRecord, ExtractedRecord.id == SearchDocument.extracted_record_id)
            .where(
                or_(
                    SearchDocument.translated_english.ilike(pattern),
                    SearchDocument.original_text.ilike(pattern),
                )
            )
            .order_by(SearchDocument.indexed_at.desc())
            .limit(limit)
        )
        rows = db.execute(stmt).all()
        results: list[SearchResult] = []
        for doc, record in rows:
            original = (doc.original_text or '').lower()
            translated = (doc.translated_english or '').lower()
            matched_on = 'translated_english' if query.lower() in translated else 'original_text'
            if query.lower() in original and query.lower() in translated:
                matched_on = 'both'
            results.append(SearchResult(record=record, matched_on=matched_on, search_document=doc))
        return results

class OpenSearchAdapterStub(SearchIndex):
    adapter_name = 'opensearch_stub'
    index_version = 'opensearch-v1-stub'

    def index_record(self, db: Session, record: ExtractedRecord) -> SearchDocument:
        return DatabaseSearchIndex().index_record(db, record)

    def search_records(self, db: Session, query: str, limit: int = 50) -> list[SearchResult]:
        raise NotImplementedError('OpenSearch adapter is not wired yet; use DatabaseSearchIndex for query execution for now.')
