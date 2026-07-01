"""Durable token outbox and session-scoped admin challenges.

Revision ID: 20260701_no_medium_plus_final_pass
Revises: 20260701_final_zero_mediums_session_hardening
"""
from __future__ import annotations

from typing import Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20260701_no_medium_plus_final_pass"
down_revision: Union[str, None] = "20260701_final_zero_mediums_session_hardening"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("ck_email_outbox_status", "email_outbox", type_="check")
    op.create_check_constraint(
        "ck_email_outbox_status",
        "email_outbox",
        "status IN ('pending', 'sent', 'failed', 'superseded')",
    )
    op.add_column("usuarios", sa.Column("mfa_totp_secret_enc", sa.String(length=1024), nullable=True))
    op.add_column("usuarios", sa.Column("mfa_totp_pending_secret_enc", sa.String(length=1024), nullable=True))
    op.create_table(
        "admin_step_up_challenges",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("session_id", sa.String(length=64), nullable=False),
        sa.Column("challenge_hash", sa.String(length=128), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("failed_attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.ForeignKeyConstraint(["user_id"], ["usuarios.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("status IN ('pending', 'sent', 'consumed', 'failed', 'superseded', 'expired', 'locked')", name="ck_admin_step_up_status"),
    )
    op.create_index("ix_admin_step_up_challenges_user_id", "admin_step_up_challenges", ["user_id"])
    op.create_index("ix_admin_step_up_challenges_session_id", "admin_step_up_challenges", ["session_id"])
    op.create_index("ix_admin_step_up_challenges_status", "admin_step_up_challenges", ["status"])
    op.create_index("ix_admin_step_up_challenges_expires_at", "admin_step_up_challenges", ["expires_at"])
    op.create_index("ix_admin_step_up_challenges_requested_at", "admin_step_up_challenges", ["requested_at"])
    op.create_index("ix_admin_step_up_challenges_challenge_hash", "admin_step_up_challenges", ["challenge_hash"])


def downgrade() -> None:
    op.drop_index("ix_admin_step_up_challenges_challenge_hash", table_name="admin_step_up_challenges")
    op.drop_index("ix_admin_step_up_challenges_requested_at", table_name="admin_step_up_challenges")
    op.drop_index("ix_admin_step_up_challenges_expires_at", table_name="admin_step_up_challenges")
    op.drop_index("ix_admin_step_up_challenges_status", table_name="admin_step_up_challenges")
    op.drop_index("ix_admin_step_up_challenges_session_id", table_name="admin_step_up_challenges")
    op.drop_index("ix_admin_step_up_challenges_user_id", table_name="admin_step_up_challenges")
    op.drop_table("admin_step_up_challenges")
    op.drop_column("usuarios", "mfa_totp_pending_secret_enc")
    op.drop_column("usuarios", "mfa_totp_secret_enc")
    op.drop_constraint("ck_email_outbox_status", "email_outbox", type_="check")
    op.create_check_constraint("ck_email_outbox_status", "email_outbox", "status IN ('pending', 'sent', 'failed')")
