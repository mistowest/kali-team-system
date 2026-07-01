"""post review hardening

Revision ID: 20260630_post_review_hardening
Revises: 20260630_fix_review_findings
Create Date: 2026-06-30
"""
from typing import Union

from alembic import op
import sqlalchemy as sa

revision = "20260630_post_review_hardening"
down_revision: Union[str, None] = "20260630_fix_review_findings"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("usuarios", sa.Column("last_authenticated_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("email_outbox", sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("email_outbox", sa.Column("purged_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_email_outbox_expires_at", "email_outbox", ["expires_at"])
    op.create_index("ix_email_outbox_purged_at", "email_outbox", ["purged_at"])
    op.execute("""
        UPDATE email_outbox
           SET expires_at = COALESCE(sent_at, created_at) + interval '14 days'
         WHERE expires_at IS NULL
    """)


def downgrade() -> None:
    op.drop_index("ix_email_outbox_purged_at", table_name="email_outbox")
    op.drop_index("ix_email_outbox_expires_at", table_name="email_outbox")
    op.drop_column("email_outbox", "purged_at")
    op.drop_column("email_outbox", "expires_at")
    op.drop_column("usuarios", "last_authenticated_at")
