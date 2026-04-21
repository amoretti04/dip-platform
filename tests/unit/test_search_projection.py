from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, ExtractedRecord, SearchDocument
from apps.api.app.services.search_projection import SearchProjectionService
from apps.api.app.services.multilingual import MultilingualService
from packages.search.src.index import DatabaseSearchIndex, OpenSearchAdapterStub


def setup_db():
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    return Session()


def test_search_document_projection_persists_separate_index_record():
    db = setup_db()
    record = ExtractedRecord(record_uid='r1', source_id='s1', source_url='https://e/1', parser_version='v1', extraction_status='parsed', payload_json={'fields': {'title': 'Insolvenzverfahren Acme GmbH'}, 'text_preview': 'Gericht ordnet Investorensuche an'})
    db.add(record)
    db.flush()
    MultilingualService().enrich_record(record)
    doc = SearchProjectionService().project_record(db, record)
    db.commit()
    assert doc.id is not None
    stored = db.query(SearchDocument).one()
    assert stored.extracted_record_id == record.id
    assert 'investor search' in ' '.join(stored.normalized_terms_json)


def test_database_search_uses_search_documents_not_raw_records():
    db = setup_db()
    record = ExtractedRecord(record_uid='r1', source_id='s1', source_url='https://e/1', parser_version='v1', extraction_status='parsed', payload_json={'fields': {'title': 'Bankruptcy filing Acme'}, 'text_preview': 'Court appoints administrator'})
    db.add(record)
    db.flush()
    MultilingualService().enrich_record(record)
    SearchProjectionService(DatabaseSearchIndex()).project_record(db, record)
    db.commit()
    results = DatabaseSearchIndex().search_records(db, 'administrator')
    assert len(results) == 1
    assert results[0].search_document is not None


def test_opensearch_stub_can_project_even_before_search_is_enabled():
    db = setup_db()
    record = ExtractedRecord(record_uid='r1', source_id='s1', source_url='https://e/1', parser_version='v1', extraction_status='parsed', payload_json={'fields': {'title': 'Bankruptcy filing Acme'}, 'text_preview': 'Court appoints administrator'})
    db.add(record)
    db.flush()
    MultilingualService().enrich_record(record)
    doc = SearchProjectionService(OpenSearchAdapterStub()).project_record(db, record)
    assert doc.index_version is not None
