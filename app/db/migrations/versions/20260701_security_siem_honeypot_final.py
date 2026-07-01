"""SIEM, honeypot, strong MFA hardening and security blocklist.

Revision ID: 20260701_security_siem_honeypot_final
Revises: 20260701_no_medium_plus_final_pass
"""
from __future__ import annotations

from typing import Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20260701_security_siem_honeypot_final"
down_revision: Union[str, None] = "20260701_no_medium_plus_final_pass"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("usuarios", sa.Column("mfa_enrolled_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("usuarios", sa.Column("strong_mfa_failed_attempts", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("usuarios", sa.Column("strong_mfa_locked_until", sa.DateTime(timezone=True), nullable=True))
    op.add_column("usuarios", sa.Column("strong_mfa_last_used_timestep", sa.Integer(), nullable=True))

    op.create_table(
        "security_ip_blocks",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("client_addr", sa.String(length=45), nullable=False),
        sa.Column("reason", sa.String(length=200), nullable=False),
        sa.Column("source_event", sa.String(length=100), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("blocked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("permanent", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("executing_user", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("unblocked_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("unblocked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(["executing_user"], ["usuarios.id"]),
        sa.ForeignKeyConstraint(["unblocked_by"], ["usuarios.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_security_ip_blocks_client_addr", "security_ip_blocks", ["client_addr"])
    op.create_index("ix_security_ip_blocks_active", "security_ip_blocks", ["active"])
    op.create_index("ix_security_ip_blocks_blocked_until", "security_ip_blocks", ["blocked_until"])
    op.create_index("ix_security_ip_blocks_source_event", "security_ip_blocks", ["source_event"])

    op.create_table(
        "security_signals",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("event_type", sa.String(length=100), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("client_addr", sa.String(length=45), nullable=True),
        sa.Column("executing_user", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("interpretation", sa.Text(), nullable=False),
        sa.Column("action_taken", sa.String(length=100), nullable=False, server_default="logged"),
        sa.Column("score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(["executing_user"], ["usuarios.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_security_signals_event_type", "security_signals", ["event_type"])
    op.create_index("ix_security_signals_severity", "security_signals", ["severity"])
    op.create_index("ix_security_signals_client_addr", "security_signals", ["client_addr"])


def downgrade() -> None:
    op.drop_index("ix_security_signals_client_addr", table_name="security_signals")
    op.drop_index("ix_security_signals_severity", table_name="security_signals")
    op.drop_index("ix_security_signals_event_type", table_name="security_signals")
    op.drop_table("security_signals")
    op.drop_index("ix_security_ip_blocks_source_event", table_name="security_ip_blocks")
    op.drop_index("ix_security_ip_blocks_blocked_until", table_name="security_ip_blocks")
    op.drop_index("ix_security_ip_blocks_active", table_name="security_ip_blocks")
    op.drop_index("ix_security_ip_blocks_client_addr", table_name="security_ip_blocks")
    op.drop_table("security_ip_blocks")
    op.drop_column("usuarios", "strong_mfa_last_used_timestep")
    op.drop_column("usuarios", "strong_mfa_locked_until")
    op.drop_column("usuarios", "strong_mfa_failed_attempts")
    op.drop_column("usuarios", "mfa_enrolled_at")
