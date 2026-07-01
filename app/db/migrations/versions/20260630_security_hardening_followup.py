"""security hardening follow-up

Revision ID: 20260630_security_hardening_followup
Revises: 20260629_security_baseline
Create Date: 2026-06-30
"""
from typing import Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260630_security_hardening_followup"
down_revision: Union[str, None] = "20260629_security_baseline"
branch_labels = None
depends_on = None


def _uuid_pk() -> sa.Column:
    return sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()"), nullable=False)


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def upgrade() -> None:
    op.add_column("comentarios", sa.Column("moderation_reason", sa.Text(), nullable=True))
    op.add_column("comentarios", sa.Column("moderation_version", sa.Integer(), nullable=False, server_default="0"))

    op.create_table(
        "comment_moderation_events",
        _uuid_pk(),
        sa.Column("comment_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("comentarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("moderator_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("usuarios.id"), nullable=False),
        sa.Column("approved", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("previous_status", sa.String(20), nullable=True),
        sa.Column("moderation_version", sa.Integer(), nullable=False),
        *_timestamps(),
    )
    op.create_index("ix_comment_moderation_events_comment_id", "comment_moderation_events", ["comment_id"])
    op.create_index("ix_comment_moderation_events_moderator_id", "comment_moderation_events", ["moderator_id"])

    op.create_table(
        "email_outbox",
        _uuid_pk(),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True),
        sa.Column("to_email", sa.String(255), nullable=False),
        sa.Column("purpose", sa.String(40), nullable=False),
        sa.Column("subject", sa.String(255), nullable=False),
        sa.Column("body_text", sa.Text(), nullable=False),
        sa.Column("body_html", sa.Text(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata_json", postgresql.JSONB(), nullable=True),
        *_timestamps(),
        sa.CheckConstraint("purpose IN ('email_verification', 'password_reset', 'admin_mfa')", name="ck_email_outbox_purpose"),
        sa.CheckConstraint("status IN ('pending', 'sent', 'failed')", name="ck_email_outbox_status"),
    )
    op.create_index("ix_email_outbox_user_id", "email_outbox", ["user_id"])
    op.create_index("ix_email_outbox_to_email", "email_outbox", ["to_email"])
    op.create_index("ix_email_outbox_purpose", "email_outbox", ["purpose"])
    op.create_index("ix_email_outbox_status", "email_outbox", ["status"])

    for table_name in ("comment_moderation_events", "email_outbox"):
        op.execute(sa.text(f"""
            CREATE TRIGGER trg_{table_name}_updated_at
            BEFORE UPDATE ON {table_name}
            FOR EACH ROW EXECUTE FUNCTION set_updated_at()
        """))


def downgrade() -> None:
    for table_name in ("email_outbox", "comment_moderation_events"):
        op.execute(sa.text(f"DROP TRIGGER IF EXISTS trg_{table_name}_updated_at ON {table_name}"))
    op.drop_index("ix_email_outbox_status", table_name="email_outbox")
    op.drop_index("ix_email_outbox_purpose", table_name="email_outbox")
    op.drop_index("ix_email_outbox_to_email", table_name="email_outbox")
    op.drop_index("ix_email_outbox_user_id", table_name="email_outbox")
    op.drop_table("email_outbox")
    op.drop_index("ix_comment_moderation_events_moderator_id", table_name="comment_moderation_events")
    op.drop_index("ix_comment_moderation_events_comment_id", table_name="comment_moderation_events")
    op.drop_table("comment_moderation_events")
    op.drop_column("comentarios", "moderation_version")
    op.drop_column("comentarios", "moderation_reason")
