from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, ExtractedRecord
from apps.api.app.services.multilingual import MultilingualService


def setup_db():
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    return Session()


def test_language_detection_and_translation_preserve_original_text():
    service = MultilingualService()
    record = ExtractedRecord(record_uid='r1', source_id='s1', source_url='https://e/1', parser_version='v1', extraction_status='parsed', payload_json={'fields': {'title': 'Insolvenzverfahren Acme GmbH'}, 'text_preview': 'Gericht ordnet Investorensuche an'})
    result = service.enrich_record(record)
    assert result.original_language == 'de'
    assert record.translated_english is not None
    assert 'insolvency' in record.translated_english.lower() or 'proceeding' in record.translated_english.lower()
    assert record.payload_json['multilingual']['original_text'].startswith('Insolvenzverfahren')


def test_multilingual_search_matches_original_and_translated_text():
    db = setup_db()
    service = MultilingualService()
    german = ExtractedRecord(record_uid='r1', source_id='s1', source_url='https://e/1', parser_version='v1', extraction_status='parsed', payload_json={'fields': {'title': 'Insolvenzverfahren Acme GmbH'}, 'text_preview': 'Gericht ordnet Investorensuche an'})
    english = ExtractedRecord(record_uid='r2', source_id='s1', source_url='https://e/2', parser_version='v1', extraction_status='parsed', payload_json={'fields': {'title': 'Bankruptcy filing Beta Ltd'}, 'text_preview': 'Court appoints administrator'})
    service.enrich_record(german)
    service.enrich_record(english)
    db.add_all([german, english])
    db.commit()
    results_de = service.search_records(db, 'Insolvenzverfahren')
    results_en = service.search_records(db, 'investor search')
    assert any(r['record_uid'] == 'r1' for r in results_de)
    assert any(r['record_uid'] == 'r1' for r in results_en)
