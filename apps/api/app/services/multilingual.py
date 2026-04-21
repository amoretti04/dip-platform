from __future__ import annotations
from dataclasses import dataclass
from sqlalchemy import select
from sqlalchemy.orm import Session
from apps.api.app.services.source_cards import SourceCardRepository
from packages.domain.src.models import ExtractedRecord, ProceedingDocument, ProceedingEvent, SearchDocument
from packages.search.src.index import DatabaseSearchIndex, OpenSearchAdapterStub, SearchIndex

LANGUAGE_HINTS = {
    'de': ['insolvenz', 'gmbh', 'verfahren', 'gericht', 'schuldner'],
    'fr': ['redressement', 'judiciaire', 'société', 'tribunal', 'liquidation'],
    'es': ['concurso', 'acreedores', 'sociedad', 'juzgado', 'administración'],
    'it': ['fallimento', 'tribunale', 'societa', 'società', 'concordato'],
    'nl': ['faillissement', 'rechtbank', 'vennootschap', 'curator'],
    'en': ['bankruptcy', 'administration', 'company', 'court', 'insolvency'],
}
DEFAULT_TRANSLATION_MAP = {
    'de': {'insolvenzverfahren': 'insolvency proceeding', 'insolvenz': 'insolvency', 'verfahren': 'proceeding', 'gericht': 'court', 'schuldner': 'debtor', 'investorensuche': 'investor search'},
    'fr': {'redressement judiciaire': 'judicial reorganization', 'liquidation': 'liquidation', 'tribunal': 'court', 'société': 'company'},
    'es': {'concurso de acreedores': 'insolvency proceeding', 'juzgado': 'court', 'sociedad': 'company'},
    'it': {'fallimento': 'bankruptcy', 'tribunale': 'court', 'concordato': 'restructuring plan'},
    'nl': {'faillissement': 'bankruptcy', 'rechtbank': 'court', 'curator': 'administrator'},
}

@dataclass(slots=True)
class TranslationOutput:
    translated_text: str | None
    confidence: float
    provider_name: str

@dataclass(slots=True)
class MultilingualResult:
    original_language: str
    translated_english: str | None
    original_text: str
    translation_confidence: float

class TranslationProvider:
    provider_name = 'base'

    def translate(self, text: str, language: str, glossary: dict[str, str] | None = None) -> TranslationOutput:
        raise NotImplementedError

class HeuristicDictionaryTranslationProvider(TranslationProvider):
    provider_name = 'heuristic_dictionary_v1'

    def translate(self, text: str, language: str, glossary: dict[str, str] | None = None) -> TranslationOutput:
        if not text:
            return TranslationOutput(translated_text=None, confidence=0.0, provider_name=self.provider_name)
        if language == 'en':
            return TranslationOutput(translated_text=text, confidence=0.95, provider_name=self.provider_name)
        translated = text
        replacements = dict(DEFAULT_TRANSLATION_MAP.get(language, {}))
        if glossary:
            replacements.update({k.lower(): v for k, v in glossary.items()})
        for src, target in sorted(replacements.items(), key=lambda x: len(x[0]), reverse=True):
            translated = translated.replace(src, target).replace(src.title(), target.title())
        confidence = 0.65 if translated != text else 0.35
        return TranslationOutput(translated_text=translated, confidence=confidence, provider_name=self.provider_name)

class MultilingualService:
    def __init__(self, *, search_index: SearchIndex | None = None, translation_provider: TranslationProvider | None = None, source_card_repository: SourceCardRepository | None = None) -> None:
        self.search_index = search_index or DatabaseSearchIndex()
        self.translation_provider = translation_provider or HeuristicDictionaryTranslationProvider()
        self.source_card_repository = source_card_repository or SourceCardRepository()

    def enrich_record(self, db: Session | None, record: ExtractedRecord | None = None) -> MultilingualResult:
        if record is None:
            record = db  # type: ignore[assignment]
            db = None
        payload = record.payload_json or {}
        fields = payload.get('fields') or {}
        original_text = ' '.join(filter(None, [fields.get('title'), payload.get('text_preview')])).strip()
        language = record.original_language or self.detect_language(original_text)
        glossary = self._keyword_glossary(record.source_id, language)
        translation = self.translation_provider.translate(original_text, language, glossary)
        normalized_terms = self.normalize_terms(original_text, language, glossary)
        record.original_language = language
        record.translated_english = translation.translated_text
        payload['multilingual'] = {
            'original_language': language,
            'original_text': original_text,
            'translated_english': translation.translated_text,
            'translation_confidence': translation.confidence,
            'translation_provenance': {'service': translation.provider_name, 'derived_from': 'payload.fields.title + text_preview', 'keyword_pack_terms': sorted(glossary.keys())[:20]},
            'normalized_terms': normalized_terms,
        }
        record.payload_json = payload
        if db is not None:
            self._sync_proceeding_entities(db, record, original_text, translation.translated_text)
        return MultilingualResult(original_language=language, translated_english=translation.translated_text, original_text=original_text, translation_confidence=translation.confidence)

    def _keyword_glossary(self, source_id: str, language: str) -> dict[str, str]:
        try:
            card = self.source_card_repository.load(source_id)
        except FileNotFoundError:
            return {}
        keyword_pack = card.get('keyword_pack') or []
        glossary: dict[str, str] = {}
        for item in keyword_pack:
            if isinstance(item, str):
                glossary[item.lower()] = item.lower()
            elif isinstance(item, dict):
                src = (item.get('term') or item.get('source') or '').strip().lower()
                dst = (item.get('normalized') or item.get('english') or item.get('translation') or src).strip().lower()
                if src:
                    glossary[src] = dst
        return glossary

    def normalize_terms(self, text: str, language: str, glossary: dict[str, str]) -> list[str]:
        text_l = (text or '').lower()
        normalized = []
        for term, target in glossary.items():
            if term in text_l and target not in normalized:
                normalized.append(target)
        for term, target in DEFAULT_TRANSLATION_MAP.get(language, {}).items():
            if term in text_l and target not in normalized:
                normalized.append(target)
        return normalized

    def _sync_proceeding_entities(self, db: Session, record: ExtractedRecord, original_text: str, translated: str | None) -> None:
        if not record.proceeding_id or not original_text:
            return
        event = db.scalar(select(ProceedingEvent).where(ProceedingEvent.proceeding_id == record.proceeding_id, ProceedingEvent.event_type == 'source_notice'))
        if event is None:
            event = ProceedingEvent(proceeding_id=record.proceeding_id, event_type='source_notice', description_original=original_text, description_en=translated)
            db.add(event)
        elif not event.description_original:
            event.description_original = original_text
            event.description_en = translated
        if record.raw_artifact_id:
            doc = db.scalar(select(ProceedingDocument).where(ProceedingDocument.proceeding_id == record.proceeding_id, ProceedingDocument.raw_artifact_id == record.raw_artifact_id))
            if doc is None:
                db.add(ProceedingDocument(proceeding_id=record.proceeding_id, document_type='source_artifact', raw_artifact_id=record.raw_artifact_id))

    def detect_language(self, text: str) -> str:
        text_l = (text or '').lower()
        best = ('en', 0)
        for code, terms in LANGUAGE_HINTS.items():
            score = sum(1 for term in terms if term in text_l)
            if score > best[1]:
                best = (code, score)
        return best[0]

    def search_records(self, db: Session, query: str, limit: int = 50) -> list[dict]:
        projected = db.scalar(select(SearchDocument.id).limit(1))
        if projected is None and getattr(self.search_index, 'adapter_name', '') == 'database':
            from apps.api.app.services.search_projection import SearchProjectionService
            projector = SearchProjectionService(self.search_index)
            for record in db.scalars(select(ExtractedRecord)):
                projector.project_record(db, record)
            db.commit()
        results = self.search_index.search_records(db, query, limit)
        output = []
        for item in results:
            record = item.record
            payload = record.payload_json or {}
            multi = payload.get('multilingual') or {}
            output.append({
                'id': record.id,
                'record_uid': record.record_uid,
                'source_id': record.source_id,
                'source_url': record.source_url,
                'parser_version': record.parser_version,
                'extraction_status': record.extraction_status,
                'extraction_confidence': record.extraction_confidence,
                'original_language': record.original_language,
                'translated_english': record.translated_english,
                'company_id': record.company_id,
                'proceeding_id': record.proceeding_id,
                'matched_on': item.matched_on,
                'translation_confidence': multi.get('translation_confidence'),
                'translation_provenance': multi.get('translation_provenance'),
                'normalized_terms': multi.get('normalized_terms') or [],
                'search_adapter': getattr(self.search_index, 'adapter_name', 'unknown'),
                'search_document_id': getattr(item.search_document, 'id', None),
                'index_version': getattr(item.search_document, 'index_version', None),
            })
        return output

    def available_search_adapters(self) -> list[str]:
        return [DatabaseSearchIndex.adapter_name, OpenSearchAdapterStub.adapter_name]
