"""dead letter items

Revision ID: 0002_dead_letter_items
Revises: 0001_release1_foundation
Create Date: 2026-04-21
"""
from alembic import op
import sqlalchemy as sa
revision = "0002_dead_letter_items"
down_revision = "0001_release1_foundation"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("dead_letter_items", sa.Column("id", sa.String(length=36), primary_key=True), sa.Column("source_id", sa.String(length=255), nullable=False), sa.Column("run_id", sa.String(length=36)), sa.Column("source_url", sa.Text()), sa.Column("storage_key", sa.Text()), sa.Column("failure_stage", sa.String(length=100), nullable=False), sa.Column("error_message", sa.Text(), nullable=False), sa.Column("payload_context_json", sa.JSON()), sa.Column("retryable", sa.Integer(), nullable=False), sa.Column("status", sa.String(length=50), nullable=False), sa.Column("created_at", sa.DateTime()), sa.Column("updated_at", sa.DateTime()))

def downgrade():
    op.drop_table("dead_letter_items")
