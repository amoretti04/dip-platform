"""release1 foundation

Revision ID: 0001_release1_foundation
Revises:
Create Date: 2026-04-21
"""
from alembic import op
import sqlalchemy as sa
revision = "0001_release1_foundation"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("sources", sa.Column("id", sa.String(length=36), primary_key=True), sa.Column("source_id", sa.String(length=255), nullable=False), sa.Column("name", sa.String(length=500), nullable=False), sa.Column("website_url", sa.Text(), nullable=False), sa.Column("category", sa.String(length=100), nullable=False), sa.Column("country", sa.String(length=100), nullable=False), sa.Column("language", sa.String(length=50), nullable=False), sa.Column("tier", sa.Integer(), nullable=False), sa.Column("source_priority", sa.String(length=100)), sa.Column("jurisdiction", sa.String(length=100)), sa.Column("connector_type", sa.String(length=50), nullable=False), sa.Column("parser_method", sa.String(length=100), nullable=False), sa.Column("schedule_sla", sa.String(length=100)), sa.Column("anti_bot_risk", sa.String(length=100)), sa.Column("legal_compliance_note", sa.Text()), sa.Column("expected_signal_type", sa.Text()), sa.Column("opportunity_yield_estimate", sa.String(length=100)), sa.Column("count_estimate", sa.String(length=100)), sa.Column("count_estimate_basis", sa.Text()), sa.Column("advanced_filtering_capability", sa.Text()), sa.Column("keywords", sa.Text()), sa.Column("company_information_collection", sa.Text()), sa.Column("proceedings_document_collection", sa.Text()), sa.Column("implementation_notes", sa.Text()), sa.Column("legal_review_status", sa.String(length=50), nullable=False), sa.Column("release_wave", sa.String(length=50), nullable=False), sa.Column("created_at", sa.DateTime()), sa.Column("updated_at", sa.DateTime()))
    op.create_index("ix_sources_source_id", "sources", ["source_id"], unique=True)
    op.create_table("source_schedules", sa.Column("id", sa.String(length=36), primary_key=True), sa.Column("source_id_fk", sa.String(length=36), sa.ForeignKey("sources.id")), sa.Column("cron_expression", sa.String(length=100)), sa.Column("interval_minutes", sa.Integer()), sa.Column("business_hours_only", sa.Integer()), sa.Column("timezone", sa.String(length=100)), sa.Column("sla_hours", sa.Integer()), sa.Column("created_at", sa.DateTime()), sa.Column("updated_at", sa.DateTime()))
    op.create_table("source_card_versions", sa.Column("id", sa.String(length=36), primary_key=True), sa.Column("source_id_fk", sa.String(length=36), sa.ForeignKey("sources.id")), sa.Column("version", sa.Integer(), nullable=False), sa.Column("card_json", sa.JSON(), nullable=False), sa.Column("checksum_sha256", sa.String(length=64), nullable=False), sa.Column("active", sa.Integer(), nullable=False), sa.Column("created_at", sa.DateTime()), sa.Column("updated_at", sa.DateTime()))
    op.create_table("raw_artifacts", sa.Column("id", sa.String(length=36), primary_key=True), sa.Column("source_id", sa.String(length=255), nullable=False), sa.Column("source_url", sa.Text(), nullable=False), sa.Column("storage_key", sa.Text(), nullable=False), sa.Column("content_type", sa.String(length=100)), sa.Column("sha256", sa.String(length=64), nullable=False), sa.Column("fetched_at", sa.DateTime()), sa.Column("created_at", sa.DateTime()), sa.Column("updated_at", sa.DateTime()))
    op.create_table("extracted_records", sa.Column("id", sa.String(length=36), primary_key=True), sa.Column("record_uid", sa.String(length=80), nullable=False), sa.Column("source_id", sa.String(length=255), nullable=False), sa.Column("source_url", sa.Text(), nullable=False), sa.Column("raw_artifact_id", sa.String(length=36), sa.ForeignKey("raw_artifacts.id")), sa.Column("parser_version", sa.String(length=255), nullable=False), sa.Column("extraction_status", sa.String(length=50), nullable=False), sa.Column("extraction_confidence", sa.Float()), sa.Column("original_language", sa.String(length=20)), sa.Column("translated_english", sa.Text()), sa.Column("payload_json", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime()), sa.Column("updated_at", sa.DateTime()))
    op.create_index("ix_extracted_records_record_uid", "extracted_records", ["record_uid"], unique=True)

def downgrade():
    op.drop_index("ix_extracted_records_record_uid", table_name="extracted_records")
    op.drop_table("extracted_records")
    op.drop_table("raw_artifacts")
    op.drop_table("source_card_versions")
    op.drop_table("source_schedules")
    op.drop_index("ix_sources_source_id", table_name="sources")
    op.drop_table("sources")
