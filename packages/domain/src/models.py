from __future__ import annotations
from datetime import datetime
import uuid
from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

def uuid_str() -> str:
    return str(uuid.uuid4())

class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Source(TimestampMixin, Base):
    __tablename__ = "sources"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    source_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(500))
    website_url: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(100))
    country: Mapped[str] = mapped_column(String(100))
    language: Mapped[str] = mapped_column(String(50))
    tier: Mapped[int] = mapped_column(Integer, index=True)
    source_priority: Mapped[str | None] = mapped_column(String(100), nullable=True)
    jurisdiction: Mapped[str | None] = mapped_column(String(100), nullable=True)
    connector_type: Mapped[str] = mapped_column(String(50))
    parser_method: Mapped[str] = mapped_column(String(100))
    schedule_sla: Mapped[str | None] = mapped_column(String(100), nullable=True)
    anti_bot_risk: Mapped[str | None] = mapped_column(String(100), nullable=True)
    legal_compliance_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    expected_signal_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    opportunity_yield_estimate: Mapped[str | None] = mapped_column(String(100), nullable=True)
    count_estimate: Mapped[str | None] = mapped_column(String(100), nullable=True)
    count_estimate_basis: Mapped[str | None] = mapped_column(Text, nullable=True)
    advanced_filtering_capability: Mapped[str | None] = mapped_column(Text, nullable=True)
    keywords: Mapped[str | None] = mapped_column(Text, nullable=True)
    company_information_collection: Mapped[str | None] = mapped_column(Text, nullable=True)
    proceedings_document_collection: Mapped[str | None] = mapped_column(Text, nullable=True)
    implementation_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    legal_review_status: Mapped[str] = mapped_column(String(50), default="required")
    release_wave: Mapped[str] = mapped_column(String(50), default="release_1")

    schedules: Mapped[list["SourceSchedule"]] = relationship(back_populates="source", cascade="all, delete-orphan")
    card_versions: Mapped[list["SourceCardVersion"]] = relationship(back_populates="source", cascade="all, delete-orphan")

class SourceSchedule(TimestampMixin, Base):
    __tablename__ = "source_schedules"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    source_id_fk: Mapped[str] = mapped_column(ForeignKey("sources.id"), index=True)
    cron_expression: Mapped[str | None] = mapped_column(String(100), nullable=True)
    interval_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    business_hours_only: Mapped[int] = mapped_column(Integer, default=0)
    timezone: Mapped[str | None] = mapped_column(String(100), nullable=True)
    sla_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source: Mapped["Source"] = relationship(back_populates="schedules")

class SourceCardVersion(TimestampMixin, Base):
    __tablename__ = "source_card_versions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    source_id_fk: Mapped[str] = mapped_column(ForeignKey("sources.id"), index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    card_json: Mapped[dict] = mapped_column(JSON)
    checksum_sha256: Mapped[str] = mapped_column(String(64))
    active: Mapped[int] = mapped_column(Integer, default=1)
    source: Mapped["Source"] = relationship(back_populates="card_versions")
    __table_args__ = (UniqueConstraint("source_id_fk", "version", name="uq_source_card_version"),)

class ConnectorRun(TimestampMixin, Base):
    __tablename__ = "connector_runs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    source_id: Mapped[str] = mapped_column(String(255), index=True)
    run_status: Mapped[str] = mapped_column(String(50))
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    records_emitted: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

class RawArtifact(TimestampMixin, Base):
    __tablename__ = "raw_artifacts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    source_id: Mapped[str] = mapped_column(String(255), index=True)
    source_url: Mapped[str] = mapped_column(Text)
    storage_key: Mapped[str] = mapped_column(Text, unique=True)
    content_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class ExtractedRecord(TimestampMixin, Base):
    __tablename__ = "extracted_records"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    record_uid: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    source_id: Mapped[str] = mapped_column(String(255), index=True)
    source_url: Mapped[str] = mapped_column(Text)
    raw_artifact_id: Mapped[str | None] = mapped_column(ForeignKey("raw_artifacts.id"), nullable=True)
    parser_version: Mapped[str] = mapped_column(String(255))
    extraction_status: Mapped[str] = mapped_column(String(50), default="parsed")
    extraction_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    original_language: Mapped[str | None] = mapped_column(String(20), nullable=True)
    translated_english: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload_json: Mapped[dict] = mapped_column(JSON)
    company_id: Mapped[str | None] = mapped_column(ForeignKey("companies.id"), nullable=True)
    proceeding_id: Mapped[str | None] = mapped_column(ForeignKey("proceedings.id"), nullable=True)


class SearchDocument(TimestampMixin, Base):
    __tablename__ = "search_documents"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    extracted_record_id: Mapped[str] = mapped_column(ForeignKey("extracted_records.id"), unique=True, index=True)
    source_id: Mapped[str] = mapped_column(String(255), index=True)
    company_id: Mapped[str | None] = mapped_column(ForeignKey("companies.id"), nullable=True)
    proceeding_id: Mapped[str | None] = mapped_column(ForeignKey("proceedings.id"), nullable=True)
    original_language: Mapped[str | None] = mapped_column(String(20), nullable=True)
    original_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    translated_english: Mapped[str | None] = mapped_column(Text, nullable=True)
    normalized_terms_json: Mapped[list] = mapped_column(JSON, default=list)
    provenance_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    indexed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    index_version: Mapped[str | None] = mapped_column(String(50), nullable=True)

class SourceReference(TimestampMixin, Base):
    __tablename__ = "source_references"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    record_uid: Mapped[str] = mapped_column(String(80), index=True)
    source_id: Mapped[str] = mapped_column(String(255), index=True)
    source_url: Mapped[str] = mapped_column(Text)
    raw_object_key: Mapped[str] = mapped_column(Text)
    parser_version: Mapped[str] = mapped_column(String(255))
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class DeadLetterItem(TimestampMixin, Base):
    __tablename__ = "dead_letter_items"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    source_id: Mapped[str] = mapped_column(String(255), index=True)
    run_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    storage_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    failure_stage: Mapped[str] = mapped_column(String(100))
    error_message: Mapped[str] = mapped_column(Text)
    payload_context_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    retryable: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(50), default="queued")

class Company(TimestampMixin, Base): __tablename__="companies"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); name: Mapped[str]=mapped_column(String(255)); jurisdiction: Mapped[str | None]=mapped_column(String(100), nullable=True)
class CompanyAlias(TimestampMixin, Base): __tablename__="company_aliases"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); company_id: Mapped[str | None]=mapped_column(ForeignKey("companies.id"), nullable=True); alias: Mapped[str]=mapped_column(String(255))
class CompanyIdentifier(TimestampMixin, Base): __tablename__="company_identifiers"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); company_id: Mapped[str | None]=mapped_column(ForeignKey("companies.id"), nullable=True); scheme: Mapped[str]=mapped_column(String(50)); value: Mapped[str]=mapped_column(String(255))
class Proceeding(TimestampMixin, Base): __tablename__="proceedings"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); company_id: Mapped[str | None]=mapped_column(ForeignKey("companies.id"), nullable=True); jurisdiction: Mapped[str | None]=mapped_column(String(100), nullable=True); local_label: Mapped[str | None]=mapped_column(String(255), nullable=True); normalized_type: Mapped[str | None]=mapped_column(String(100), nullable=True)
class ProceedingEvent(TimestampMixin, Base): __tablename__="proceeding_events"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); proceeding_id: Mapped[str | None]=mapped_column(ForeignKey("proceedings.id"), nullable=True); event_type: Mapped[str]=mapped_column(String(100)); description_original: Mapped[str | None]=mapped_column(Text, nullable=True); description_en: Mapped[str | None]=mapped_column(Text, nullable=True)
class ProceedingDocument(TimestampMixin, Base): __tablename__="proceeding_documents"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); proceeding_id: Mapped[str | None]=mapped_column(ForeignKey("proceedings.id"), nullable=True); document_type: Mapped[str | None]=mapped_column(String(100), nullable=True); raw_artifact_id: Mapped[str | None]=mapped_column(ForeignKey("raw_artifacts.id"), nullable=True)
class Asset(TimestampMixin, Base): __tablename__="assets"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); proceeding_id: Mapped[str | None]=mapped_column(ForeignKey("proceedings.id"), nullable=True); asset_class: Mapped[str | None]=mapped_column(String(100), nullable=True); description: Mapped[str | None]=mapped_column(Text, nullable=True)
class Auction(TimestampMixin, Base): __tablename__="auctions"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); asset_id: Mapped[str | None]=mapped_column(ForeignKey("assets.id"), nullable=True); platform: Mapped[str | None]=mapped_column(String(255), nullable=True); open_at: Mapped[datetime | None]=mapped_column(DateTime, nullable=True); close_at: Mapped[datetime | None]=mapped_column(DateTime, nullable=True)
class Filing(TimestampMixin, Base): __tablename__="filings"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); company_id: Mapped[str | None]=mapped_column(ForeignKey("companies.id"), nullable=True); filing_type: Mapped[str | None]=mapped_column(String(100), nullable=True); filed_at: Mapped[datetime | None]=mapped_column(DateTime, nullable=True)
class NewsItem(TimestampMixin, Base): __tablename__="news_items"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); company_id: Mapped[str | None]=mapped_column(ForeignKey("companies.id"), nullable=True); headline: Mapped[str]=mapped_column(String(500)); url: Mapped[str | None]=mapped_column(Text, nullable=True)
class Opportunity(TimestampMixin, Base): __tablename__="opportunities"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); company_id: Mapped[str | None]=mapped_column(ForeignKey("companies.id"), nullable=True); proceeding_id: Mapped[str | None]=mapped_column(ForeignKey("proceedings.id"), nullable=True); score: Mapped[float | None]=mapped_column(Float, nullable=True); explanation_json: Mapped[dict | None]=mapped_column(JSON, nullable=True)
class OpportunitySignal(TimestampMixin, Base): __tablename__="opportunity_signals"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); opportunity_id: Mapped[str | None]=mapped_column(ForeignKey("opportunities.id"), nullable=True); signal_type: Mapped[str]=mapped_column(String(100)); weight: Mapped[float | None]=mapped_column(Float, nullable=True)
class MergeCandidate(TimestampMixin, Base): __tablename__="merge_candidates"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); candidate_type: Mapped[str]=mapped_column(String(50)); source_record_id: Mapped[str | None]=mapped_column(ForeignKey("extracted_records.id"), nullable=True); proposed_company_id: Mapped[str | None]=mapped_column(ForeignKey("companies.id"), nullable=True); candidate_name: Mapped[str]=mapped_column(String(255)); match_score: Mapped[float | None]=mapped_column(Float, nullable=True); status: Mapped[str]=mapped_column(String(50), default="open"); rationale_json: Mapped[dict | None]=mapped_column(JSON, nullable=True)
class AnalystReview(TimestampMixin, Base): __tablename__="analyst_reviews"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); target_type: Mapped[str]=mapped_column(String(50)); target_id: Mapped[str]=mapped_column(String(36)); decision: Mapped[str | None]=mapped_column(String(100), nullable=True); notes: Mapped[str | None]=mapped_column(Text, nullable=True)
class Watchlist(TimestampMixin, Base): __tablename__="watchlists"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); name: Mapped[str]=mapped_column(String(255))
class SavedSearch(TimestampMixin, Base): __tablename__="saved_searches"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); name: Mapped[str]=mapped_column(String(255)); query: Mapped[str]=mapped_column(Text); filters_json: Mapped[dict | None]=mapped_column(JSON, nullable=True)
class WatchlistItem(TimestampMixin, Base): __tablename__="watchlist_items"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); watchlist_id: Mapped[str]=mapped_column(ForeignKey("watchlists.id"), index=True); entity_type: Mapped[str]=mapped_column(String(50)); entity_id: Mapped[str]=mapped_column(String(36)); tag: Mapped[str | None]=mapped_column(String(100), nullable=True)
class SourceIncident(TimestampMixin, Base): __tablename__="source_incidents"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); source_id: Mapped[str]=mapped_column(String(255), index=True); dead_letter_id: Mapped[str | None]=mapped_column(ForeignKey("dead_letter_items.id"), nullable=True); owner: Mapped[str | None]=mapped_column(String(255), nullable=True); status: Mapped[str]=mapped_column(String(50), default='open'); notes: Mapped[str | None]=mapped_column(Text, nullable=True)
class AlertRule(TimestampMixin, Base): __tablename__="alert_rules"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); name: Mapped[str]=mapped_column(String(255)); rule_json: Mapped[dict]=mapped_column(JSON)
class AlertDelivery(TimestampMixin, Base): __tablename__="alert_deliveries"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); alert_rule_id: Mapped[str | None]=mapped_column(ForeignKey("alert_rules.id"), nullable=True); channel: Mapped[str]=mapped_column(String(50)); delivered_at: Mapped[datetime | None]=mapped_column(DateTime, nullable=True)
class User(TimestampMixin, Base): __tablename__="users"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); email: Mapped[str]=mapped_column(String(255), unique=True); role: Mapped[str]=mapped_column(String(50), default="analyst")
class AuditLog(TimestampMixin, Base): __tablename__="audit_logs"; id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uuid_str); actor_user_id: Mapped[str | None]=mapped_column(ForeignKey("users.id"), nullable=True); action: Mapped[str]=mapped_column(String(255)); target_type: Mapped[str]=mapped_column(String(100)); target_id: Mapped[str]=mapped_column(String(36)); metadata_json: Mapped[dict | None]=mapped_column(JSON, nullable=True)
