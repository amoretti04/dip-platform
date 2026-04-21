from pathlib import Path
from tempfile import TemporaryDirectory
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from packages.domain.src.models import Base, ExtractedRecord
from apps.api.app.services.multilingual import MultilingualService, TranslationProvider, TranslationOutput
from apps.api.app.services.source_cards import SourceCardRepository
from packages.search.src.index import OpenSearchAdapterStub

class StubProvider(TranslationProvider):
    provider_name = 'stub_provider'
    def translate(self, text: str, language: str, glossary: dict[str, str] | None = None) -> TranslationOutput:
        extra = glossary.get('investorensuche') if glossary else None
        translated = f"translated:{text}:{extra}" if text else None
        return TranslationOutput(translated_text=translated, confidence=0.88, provider_name=self.provider_name)


def test_translation_provider_and_keyword_pack_hooks_are_pluggable():
    with TemporaryDirectory() as td:
        Path(td, 'source-a.yaml').write_text('keyword_pack:\n  - source: investorensuche\n    english: investor search\n', encoding='utf-8')
        repo = SourceCardRepository(td)
        service = MultilingualService(translation_provider=StubProvider(), source_card_repository=repo)
        record = ExtractedRecord(record_uid='r1', source_id='source-a', source_url='https://e/1', parser_version='v1', extraction_status='parsed', payload_json={'fields': {'title': 'Investorensuche bei Acme GmbH'}, 'text_preview': ''})
        result = service.enrich_record(record)
        assert result.translation_confidence == 0.88
        assert record.translated_english.endswith('investor search')
        assert 'investor search' in record.payload_json['multilingual']['normalized_terms']
        assert record.payload_json['multilingual']['translation_provenance']['service'] == 'stub_provider'


def test_search_capabilities_expose_future_adapter_contract():
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    db = Session()
    service = MultilingualService(search_index=OpenSearchAdapterStub())
    assert 'opensearch_stub' in service.available_search_adapters()
    try:
        service.search_records(db, 'acme')
        raise AssertionError('expected search adapter stub to raise')
    except NotImplementedError:
        pass
