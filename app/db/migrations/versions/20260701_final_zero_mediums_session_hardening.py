"""Session-scoped admin step-up and challenge cooldown hardening.

Revision ID: 20260701_final_zero_mediums_session_hardening
Revises: 20260701_zero_mediums_followup
"""
from __future__ import annotations

from typing import Union

import sqlalchemy as sa
from alembic import op

revision = "20260701_final_zero_mediums_session_hardening"
down_revision: Union[str, None] = "20260701_zero_mediums_followup"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("usuarios", sa.Column("admin_mfa_challenge_requested_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("usuarios", sa.Column("admin_mfa_challenge_locked_until", sa.DateTime(timezone=True), nullable=True))
    op.add_column("usuarios", sa.Column("admin_mfa_challenge_session_id", sa.String(length=64), nullable=True))


def downgrade() -> None:
    op.drop_column("usuarios", "admin_mfa_challenge_session_id")
    op.drop_column("usuarios", "admin_mfa_challenge_locked_until")
    op.drop_column("usuarios", "admin_mfa_challenge_requested_at")
