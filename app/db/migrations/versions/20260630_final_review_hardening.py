"""final review hardening

Revision ID: 20260630_final_review_hardening
Revises: 20260630_post_review_hardening
Create Date: 2026-06-30
"""
from typing import Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260630_final_review_hardening"
down_revision: Union[str, None] = "20260630_post_review_hardening"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("comentarios", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("comentarios", sa.Column("deleted_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("usuarios.id"), nullable=True))
    op.add_column("comentarios", sa.Column("delete_reason", sa.Text(), nullable=True))
    op.add_column("comentarios", sa.Column("deleted_text_hash", sa.String(64), nullable=True))
    op.create_index("ix_comentarios_deleted_at", "comentarios", ["deleted_at"])
    op.add_column("usuarios", sa.Column("mfa_enabled", sa.Boolean(), nullable=False, server_default="false"))
    op.add_column("usuarios", sa.Column("mfa_verified_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_index("ix_comentarios_deleted_at", table_name="comentarios")
    op.drop_column("comentarios", "deleted_text_hash")
    op.drop_column("comentarios", "delete_reason")
    op.drop_column("comentarios", "deleted_by")
    op.drop_column("usuarios", "mfa_verified_at")
    op.drop_column("usuarios", "mfa_enabled")
    op.drop_column("comentarios", "deleted_at")
