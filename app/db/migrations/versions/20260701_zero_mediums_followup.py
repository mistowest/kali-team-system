"""Zero-medium follow-up hardening.

Revision ID: 20260701_zero_mediums_followup
Revises: 20260630_zero_medium_findings
"""
from __future__ import annotations

from typing import Union

import sqlalchemy as sa
from alembic import op

revision = "20260701_zero_mediums_followup"
down_revision: Union[str, None] = "20260630_zero_medium_findings"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("usuarios", sa.Column("admin_step_up_verified_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("usuarios", sa.Column("admin_mfa_failed_attempts", sa.Integer(), nullable=False, server_default="0"))


def downgrade() -> None:
    op.drop_column("usuarios", "admin_mfa_failed_attempts")
    op.drop_column("usuarios", "admin_step_up_verified_at")
