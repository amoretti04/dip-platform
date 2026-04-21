from __future__ import annotations
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from sqlalchemy import select
from sqlalchemy.orm import Session
from packages.domain.src.models import Company, CompanyAlias, CompanyIdentifier, ExtractedRecord, MergeCandidate, Proceeding, ProceedingDocument, ProceedingEvent

PROCEEDING_MAP = {
    'bankruptcy_filing': 'insolvency',
    'restructuring': 'restructuring',
    'administrator_appointment': 'administration',
    'asset_sale': 'asset_sale',
}

IDENTIFIER_PATTERNS = {
    'vat': re.compile(r'\b(?:VAT|USt\.?-?IdNr\.?|IVA)[:\s#-]*([A-Z]{2}[A-Z0-9]{6,14})\b', re.I),
    'registry': re.compile(r'\b(?:HRB|HRA|Company No\.?|Reg\.? No\.?)[:\s#-]*([A-Z0-9\-/]{4,20})\b', re.I),
}

@dataclass(slots=True)
class ResolutionResult:
    company_id: str | None
    proceeding_id: str | None
    merge_candidate_id: str | None

class EntityResolutionService:
    def resolve_extracted_record(self, db: Session, record: ExtractedRecord) -> ResolutionResult:
        payload = record.payload_json or {}
        fields = payload.get('fields') or {}
        title = fields.get('title') or payload.get('title') or ''
        text_preview = payload.get('text_preview') or ''
        company_name = self._extract_company_name(title, text_preview)
        identifiers = self._extract_identifiers(title, text_preview)
        if not company_name and not identifiers:
            return ResolutionResult(company_id=None, proceeding_id=None, merge_candidate_id=None)
        company = self._find_company_by_identifier(db, identifiers) or self._find_exact_company(db, company_name or '')
        merge_candidate_id = None
        if company is None and company_name:
            candidate, merge_score, score_components = self._find_similar_company(db, company_name, identifiers)
            if candidate is not None:
                merge = self._ensure_merge_candidate(db, record, candidate, company_name, merge_score, score_components)
                merge_candidate_id = merge.id
                company = candidate
            else:
                company = Company(name=company_name, jurisdiction=(payload.get('provenance', {}) or {}).get('source_id'))
                db.add(company)
                db.flush()
        if company is None:
            return ResolutionResult(company_id=None, proceeding_id=None, merge_candidate_id=merge_candidate_id)
        self._ensure_alias(db, company, company_name)
        self._ensure_identifiers(db, company, identifiers)
        record.company_id = company.id
        proceeding = self._link_proceeding(db, record, company)
        record.proceeding_id = proceeding.id if proceeding else None
        if proceeding is not None:
            self._ensure_proceeding_event(db, proceeding, title)
            self._ensure_proceeding_document(db, proceeding, record)
        db.flush()
        return ResolutionResult(company_id=record.company_id, proceeding_id=record.proceeding_id, merge_candidate_id=merge_candidate_id)

    def apply_merge_candidate(self, db: Session, candidate_id: str) -> MergeCandidate:
        candidate = db.get(MergeCandidate, candidate_id)
        if candidate is None or candidate.source_record_id is None or candidate.proposed_company_id is None:
            raise ValueError('invalid merge candidate')
        record = db.get(ExtractedRecord, candidate.source_record_id)
        company = db.get(Company, candidate.proposed_company_id)
        if record is None or company is None:
            raise ValueError('merge candidate target missing')
        self._ensure_alias(db, company, candidate.candidate_name)
        identifiers = self._extract_identifiers(candidate.candidate_name, ((record.payload_json or {}).get('text_preview') or ''))
        self._ensure_identifiers(db, company, identifiers)
        record.company_id = company.id
        proceeding = self._link_proceeding(db, record, company)
        record.proceeding_id = proceeding.id if proceeding else None
        candidate.status = 'applied'
        db.flush()
        return candidate

    def unlink_record(self, db: Session, record_id: str) -> ExtractedRecord:
        record = db.get(ExtractedRecord, record_id)
        if record is None:
            raise ValueError('record missing')
        record.company_id = None
        record.proceeding_id = None
        db.flush()
        return record

    def _extract_company_name(self, title: str, text_preview: str) -> str | None:
        candidate = title or text_preview
        candidate = re.split(r'[:|\-–]', candidate)[0].strip()
        candidate = re.sub(r'\b(bankruptcy|insolvency|insolvenz|faillite|concurso|auction|administrator|trustee|appointment)\b', '', candidate, flags=re.I).strip(' ,;')
        candidate = re.sub(r'\s+', ' ', candidate).strip(' .')
        if len(candidate) < 3:
            return None
        return candidate[:255]

    def _extract_identifiers(self, title: str, text_preview: str) -> list[tuple[str, str]]:
        text = f'{title} {text_preview}'
        found: list[tuple[str, str]] = []
        for scheme, pattern in IDENTIFIER_PATTERNS.items():
            for match in pattern.findall(text):
                value = str(match).strip().upper()
                found.append((scheme, value))
        deduped = []
        seen = set()
        for item in found:
            if item not in seen:
                deduped.append(item)
                seen.add(item)
        return deduped

    def _normalize(self, value: str) -> str:
        value = re.sub(r'[^a-z0-9 ]+', ' ', value.lower())
        return re.sub(r'\s+', ' ', value).strip()

    def _find_company_by_identifier(self, db: Session, identifiers: list[tuple[str, str]]) -> Company | None:
        if not identifiers:
            return None
        all_identifiers = list(db.scalars(select(CompanyIdentifier)))
        companies = {company.id: company for company in db.scalars(select(Company))}
        for scheme, value in identifiers:
            for identifier in all_identifiers:
                if identifier.scheme == scheme and identifier.value.upper() == value.upper():
                    return companies.get(identifier.company_id)
        return None

    def _find_exact_company(self, db: Session, company_name: str) -> Company | None:
        if not company_name:
            return None
        normalized = self._normalize(company_name)
        companies = list(db.scalars(select(Company)))
        for company in companies:
            if self._normalize(company.name) == normalized:
                return company
        aliases = list(db.scalars(select(CompanyAlias)))
        for alias in aliases:
            if self._normalize(alias.alias) == normalized:
                return db.get(Company, alias.company_id) if alias.company_id else None
        return None

    def _company_identifier_overlap(self, db: Session, company: Company, identifiers: list[tuple[str, str]]) -> int:
        if not identifiers:
            return 0
        company_identifiers = list(db.scalars(select(CompanyIdentifier).where(CompanyIdentifier.company_id == company.id)))
        company_pairs = {(item.scheme, item.value.upper()) for item in company_identifiers}
        return sum(1 for identifier in identifiers if (identifier[0], identifier[1].upper()) in company_pairs)

    def _find_similar_company(self, db: Session, company_name: str, identifiers: list[tuple[str, str]]) -> tuple[Company | None, float, dict]:
        normalized = self._normalize(company_name)
        best = None
        best_score = 0.0
        best_components: dict = {}
        for company in db.scalars(select(Company)):
            name_score = SequenceMatcher(None, normalized, self._normalize(company.name)).ratio()
            identifier_overlap = self._company_identifier_overlap(db, company, identifiers)
            score = round(min(name_score + (0.08 * identifier_overlap), 0.99), 2)
            if score > 0.82 and score > best_score:
                best = company
                best_score = score
                best_components = {'name_score': round(name_score, 2), 'identifier_overlap': identifier_overlap}
        return best, best_score, best_components

    def _ensure_alias(self, db: Session, company: Company, company_name: str | None) -> None:
        if not company_name:
            return
        if self._normalize(company.name) == self._normalize(company_name):
            return
        existing = db.scalar(select(CompanyAlias).where(CompanyAlias.company_id == company.id, CompanyAlias.alias == company_name))
        if existing is None:
            db.add(CompanyAlias(company_id=company.id, alias=company_name))

    def _ensure_identifiers(self, db: Session, company: Company, identifiers: list[tuple[str, str]]) -> None:
        for scheme, value in identifiers:
            existing = db.scalar(select(CompanyIdentifier).where(CompanyIdentifier.company_id == company.id, CompanyIdentifier.scheme == scheme, CompanyIdentifier.value == value))
            if existing is None:
                db.add(CompanyIdentifier(company_id=company.id, scheme=scheme, value=value))

    def _ensure_merge_candidate(self, db: Session, record: ExtractedRecord, company: Company, candidate_name: str, merge_score: float, score_components: dict) -> MergeCandidate:
        existing = db.scalar(select(MergeCandidate).where(MergeCandidate.source_record_id == record.id, MergeCandidate.proposed_company_id == company.id))
        if existing:
            return existing
        merge = MergeCandidate(candidate_type='company', source_record_id=record.id, proposed_company_id=company.id, candidate_name=candidate_name, match_score=merge_score, status='open', rationale_json={'strategy': 'sequence_match', **score_components})
        db.add(merge)
        db.flush()
        return merge

    def _link_proceeding(self, db: Session, record: ExtractedRecord, company: Company | None) -> Proceeding | None:
        if company is None:
            return None
        signals = ((record.payload_json or {}).get('fields') or {}).get('signals') or {}
        local_label = next(iter(signals.keys()), 'unclassified') if signals else 'unclassified'
        normalized_type = PROCEEDING_MAP.get(local_label, 'unclassified')
        existing = db.scalar(select(Proceeding).where(Proceeding.company_id == company.id, Proceeding.local_label == local_label))
        if existing:
            return existing
        proceeding = Proceeding(company_id=company.id, jurisdiction=None, local_label=local_label, normalized_type=normalized_type)
        db.add(proceeding)
        db.flush()
        return proceeding

    def _ensure_proceeding_event(self, db: Session, proceeding: Proceeding, title: str) -> None:
        if not title:
            return
        existing = db.scalar(select(ProceedingEvent).where(ProceedingEvent.proceeding_id == proceeding.id, ProceedingEvent.description_original == title))
        if existing is None:
            db.add(ProceedingEvent(proceeding_id=proceeding.id, event_type=proceeding.normalized_type or 'unclassified', description_original=title, description_en=title))

    def _ensure_proceeding_document(self, db: Session, proceeding: Proceeding, record: ExtractedRecord) -> None:
        if not record.raw_artifact_id:
            return
        existing = db.scalar(select(ProceedingDocument).where(ProceedingDocument.proceeding_id == proceeding.id, ProceedingDocument.raw_artifact_id == record.raw_artifact_id))
        if existing is None:
            db.add(ProceedingDocument(proceeding_id=proceeding.id, document_type=proceeding.local_label, raw_artifact_id=record.raw_artifact_id))
