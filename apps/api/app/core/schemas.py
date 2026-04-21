from datetime import datetime
from pydantic import BaseModel, ConfigDict

class SourceOut(BaseModel):
    id: str
    source_id: str
    name: str
    country: str
    language: str
    tier: int
    category: str
    connector_type: str
    schedule_sla: str | None
    legal_review_status: str
    model_config = ConfigDict(from_attributes=True)

class ExtractedRecordOut(BaseModel):
    id: str
    record_uid: str
    source_id: str
    source_url: str
    parser_version: str
    extraction_status: str
    extraction_confidence: float | None
    original_language: str | None
    translated_english: str | None
    company_id: str | None
    proceeding_id: str | None
    model_config = ConfigDict(from_attributes=True)

class SearchRecordOut(ExtractedRecordOut):
    matched_on: str | None = None
    translation_confidence: float | None = None
    translation_provenance: dict | None = None
    normalized_terms: list[str] = []
    search_adapter: str | None = None
    search_document_id: str | None = None
    index_version: str | None = None

class SearchCapabilitiesOut(BaseModel):
    adapters: list[str]
    active_adapter: str
    translation_provider: str

class SearchDocumentOut(BaseModel):
    id: str
    extracted_record_id: str
    source_id: str
    company_id: str | None
    proceeding_id: str | None
    original_language: str | None
    original_text: str | None
    translated_english: str | None
    normalized_terms_json: list
    provenance_json: dict | None
    indexed_at: datetime | None
    index_version: str | None
    model_config = ConfigDict(from_attributes=True)

class SavedSearchCreateIn(BaseModel):
    name: str
    query: str
    filters_json: dict | None = None

class SavedSearchOut(BaseModel):
    id: str
    name: str
    query: str
    filters_json: dict | None
    model_config = ConfigDict(from_attributes=True)

class WatchlistCreateIn(BaseModel):
    name: str

class WatchlistOut(BaseModel):
    id: str
    name: str
    model_config = ConfigDict(from_attributes=True)

class WatchlistItemCreateIn(BaseModel):
    entity_type: str
    entity_id: str
    tag: str | None = None

class WatchlistItemOut(BaseModel):
    id: str
    watchlist_id: str
    entity_type: str
    entity_id: str
    tag: str | None
    model_config = ConfigDict(from_attributes=True)

class AnalystNoteCreateIn(BaseModel):
    target_type: str
    target_id: str
    notes: str
    decision: str = 'noted'

class ConnectorRunOut(BaseModel):
    id: str
    source_id: str
    run_status: str
    records_emitted: int
    error_message: str | None
    model_config = ConfigDict(from_attributes=True)

class DeadLetterOut(BaseModel):
    id: str
    source_id: str
    run_id: str | None
    source_url: str | None
    failure_stage: str
    error_message: str
    status: str
    retryable: int
    model_config = ConfigDict(from_attributes=True)

class SourceFreshnessOut(BaseModel):
    source_id: str
    name: str
    tier: int
    interval_minutes: int | None
    sla_hours: int | None
    last_success_at: datetime | None
    minutes_since_last_success: int | None
    freshness_status: str

class CompanyOut(BaseModel):
    id: str
    name: str
    jurisdiction: str | None
    model_config = ConfigDict(from_attributes=True)

class CompanyIdentifierOut(BaseModel):
    id: str
    company_id: str | None
    scheme: str
    value: str
    model_config = ConfigDict(from_attributes=True)

class CompanyAliasOut(BaseModel):
    id: str
    company_id: str | None
    alias: str
    model_config = ConfigDict(from_attributes=True)

class ProceedingOut(BaseModel):
    id: str
    company_id: str | None
    local_label: str | None
    normalized_type: str | None
    model_config = ConfigDict(from_attributes=True)

class ProceedingEventOut(BaseModel):
    id: str
    proceeding_id: str | None
    event_type: str
    description_original: str | None
    description_en: str | None
    model_config = ConfigDict(from_attributes=True)

class ProceedingDocumentOut(BaseModel):
    id: str
    proceeding_id: str | None
    document_type: str | None
    raw_artifact_id: str | None
    original_language: str | None = None
    translated_english: str | None = None
    translation_confidence: float | None = None
    translation_provenance: dict | None = None
    model_config = ConfigDict(from_attributes=True)

class MergeCandidateOut(BaseModel):
    id: str
    candidate_type: str
    source_record_id: str | None
    proposed_company_id: str | None
    candidate_name: str
    match_score: float | None
    status: str
    model_config = ConfigDict(from_attributes=True)

class AnalystReviewOut(BaseModel):
    id: str
    target_type: str
    target_id: str
    decision: str | None
    notes: str | None
    model_config = ConfigDict(from_attributes=True)

class CompanyDetailOut(BaseModel):
    company: CompanyOut
    aliases: list[CompanyAliasOut]
    identifiers: list[CompanyIdentifierOut]
    proceedings: list[ProceedingOut]

class ProceedingDetailOut(BaseModel):
    proceeding: ProceedingOut
    events: list[ProceedingEventOut]
    documents: list[ProceedingDocumentOut]

class OpportunityOut(BaseModel):
    id: str
    company_id: str | None
    proceeding_id: str | None
    score: float | None
    explanation_json: dict | None
    model_config = ConfigDict(from_attributes=True)

class OpportunitySignalOut(BaseModel):
    id: str
    opportunity_id: str | None
    signal_type: str
    weight: float | None
    model_config = ConfigDict(from_attributes=True)

class AlertRuleOut(BaseModel):
    id: str
    name: str
    rule_json: dict
    model_config = ConfigDict(from_attributes=True)

class AlertDeliveryOut(BaseModel):
    id: str
    alert_rule_id: str | None
    channel: str
    delivered_at: datetime | None
    status: str | None = None
    model_config = ConfigDict(from_attributes=True)

class OpportunityDetailOut(BaseModel):
    opportunity: OpportunityOut
    signals: list[OpportunitySignalOut]
    related_records: list[ExtractedRecordOut]

class ScoringRuleUpdateIn(BaseModel):
    signal_weights: dict[str, float]
    boosts: dict[str, float]
    exclusions: dict[str, list[str]]
    priority_threshold: float

class CompanyFilterSummaryOut(BaseModel):
    count: int
    jurisdiction: str | None = None
    watchlist_id: str | None = None

class OpportunityFilterSummaryOut(BaseModel):
    count: int
    min_score: float | None = None
    jurisdiction: str | None = None
    normalized_type: str | None = None
    watchlist_id: str | None = None

class StaleSourceOut(BaseModel):
    source_id: str
    name: str
    tier: int
    status: str
    last_success_at: datetime | None
    hours_since_success: float | None

class SourceHealthOverviewOut(BaseModel):
    source_id: str
    name: str
    tier: int
    last_run_status: str | None
    pending_dead_letters: int
    staleness_status: str
    hours_since_success: float | int | None

class SourceIncidentCreateIn(BaseModel):
    source_id: str
    dead_letter_id: str | None = None
    owner: str | None = None
    status: str = "open"
    notes: str | None = None

class SourceIncidentOut(BaseModel):
    id: str
    source_id: str
    dead_letter_id: str | None
    owner: str | None
    status: str
    notes: str | None
    model_config = ConfigDict(from_attributes=True)

class DeadLetterDetailOut(BaseModel):
    dead_letter: DeadLetterOut
    incident: SourceIncidentOut | None = None

class UserOut(BaseModel):
    id: str
    email: str
    role: str
    model_config = ConfigDict(from_attributes=True)

class AuditLogOut(BaseModel):
    id: str
    actor_user_id: str | None
    action: str
    target_type: str
    target_id: str
    metadata_json: dict | None
    model_config = ConfigDict(from_attributes=True)
