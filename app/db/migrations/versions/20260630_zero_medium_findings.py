"""zero remaining medium production findings

Revision ID: 20260630_zero_medium_findings
Revises: 20260630_final_review_hardening
Create Date: 2026-06-30
"""
from typing import Union

from alembic import op
import sqlalchemy as sa

revision = "20260630_zero_medium_findings"
down_revision: Union[str, None] = "20260630_final_review_hardening"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("usuarios", sa.Column("admin_mfa_challenge_hash", sa.String(128), nullable=True))
    op.add_column("usuarios", sa.Column("admin_mfa_challenge_expires_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_usuarios_admin_mfa_challenge_hash", "usuarios", ["admin_mfa_challenge_hash"])

    op.drop_constraint("ck_email_outbox_purpose", "email_outbox", type_="check")
    op.create_check_constraint(
        "ck_email_outbox_purpose",
        "email_outbox",
        "purpose IN ('email_verification', 'password_reset', 'admin_mfa')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_email_outbox_purpose", "email_outbox", type_="check")
    op.create_check_constraint(
        "ck_email_outbox_purpose",
        "email_outbox",
        "purpose IN ('email_verification', 'password_reset')",
    )
    op.drop_index("ix_usuarios_admin_mfa_challenge_hash", table_name="usuarios")
    op.drop_column("usuarios", "admin_mfa_challenge_expires_at")
    op.drop_column("usuarios", "admin_mfa_challenge_hash")
