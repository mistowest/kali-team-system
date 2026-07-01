"""security baseline schema

Revision ID: 20260629_security_baseline
Revises:
Create Date: 2026-06-29
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260629_security_baseline"
down_revision = None
branch_labels = None
depends_on = None

DEFAULT_ROLES = {
    "super_admin": "Controle total",
    "content_manager": "Gerencia animes e uploads",
    "moderator": "Aprova comentarios",
    "premium_user": "Acesso premium",
    "free_user": "Acesso gratuito",
}


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def _uuid_pk() -> sa.Column:
    return sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()"), nullable=False)


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    op.execute("CREATE SCHEMA IF NOT EXISTS app_audit")
    op.execute("""
        CREATE OR REPLACE FUNCTION set_updated_at()
        RETURNS trigger AS $$
        BEGIN
            NEW.updated_at = now();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
    """)

    anime_status = postgresql.ENUM("available", "coming_soon", "unavailable", name="anime_status_enum", create_type=False)
    anime_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "roles",
        _uuid_pk(),
        sa.Column("name", sa.String(50), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        *_timestamps(),
        sa.UniqueConstraint("name", name="uq_roles_name"),
    )
    op.create_index("ix_roles_name", "roles", ["name"])

    op.create_table(
        "usuarios",
        _uuid_pk(),
        sa.Column("email_normalized", sa.String(255), nullable=False),
        sa.Column("senha_hash", sa.String(255), nullable=False),
        sa.Column("role_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("roles.id"), nullable=False),
        sa.Column("tipo_plano", sa.String(20), nullable=False, server_default="free"),
        sa.Column("plan_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("account_status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("failed_login_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("password_changed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("session_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("email_verification_token_hash", sa.String(128), nullable=True),
        sa.Column("email_verification_sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("password_reset_token_hash", sa.String(128), nullable=True),
        sa.Column("password_reset_expires_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.CheckConstraint("tipo_plano IN ('free', 'premium')", name="ck_usuarios_tipo_plano"),
        sa.CheckConstraint("account_status IN ('active', 'locked', 'suspended', 'deleted')", name="ck_usuarios_account_status"),
        sa.UniqueConstraint("email_normalized", name="uq_usuarios_email_normalized"),
    )
    op.create_index("ix_usuarios_email_normalized", "usuarios", ["email_normalized"])
    op.create_index("ix_usuarios_account_status", "usuarios", ["account_status"])
    op.create_index("ix_usuarios_email_verification_token_hash", "usuarios", ["email_verification_token_hash"])
    op.create_index("ix_usuarios_password_reset_token_hash", "usuarios", ["password_reset_token_hash"])

    op.create_table(
        "premium_entitlement_redemptions",
        _uuid_pk(),
        sa.Column("provider", sa.String(64), nullable=False),
        sa.Column("external_id", sa.String(128), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("plan", sa.String(20), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reference_hash", sa.String(64), nullable=False),
        *_timestamps(),
        sa.UniqueConstraint("provider", "external_id", name="uq_premium_entitlement_provider_external"),
        sa.UniqueConstraint("reference_hash", name="uq_premium_entitlement_reference_hash"),
    )
    op.create_index("ix_premium_entitlement_redemptions_provider", "premium_entitlement_redemptions", ["provider"])
    op.create_index("ix_premium_entitlement_redemptions_external_id", "premium_entitlement_redemptions", ["external_id"])
    op.create_index("ix_premium_entitlement_redemptions_user_id", "premium_entitlement_redemptions", ["user_id"])
    op.create_index("ix_premium_entitlement_redemptions_expires_at", "premium_entitlement_redemptions", ["expires_at"])


    op.create_table(
        "animes",
        _uuid_pk(),
        sa.Column("titulo", sa.String(255), nullable=False),
        sa.Column("sinopse", sa.Text(), nullable=True),
        sa.Column("tags", postgresql.ARRAY(sa.String(50)), nullable=True),
        sa.Column("status_disponibilidade", anime_status, nullable=False, server_default="available"),
        *_timestamps(),
    )
    op.create_index("ix_animes_titulo", "animes", ["titulo"])

    op.create_table(
        "episodes",
        _uuid_pk(),
        sa.Column("anime_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("animes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("numero", sa.Integer(), nullable=False),
        sa.Column("url_midia_protegida", sa.String(500), nullable=False),
        sa.Column("premium_only", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        *_timestamps(),
        sa.UniqueConstraint("anime_id", "numero", name="uq_episodes_anime_numero"),
    )
    op.create_index("ix_episodes_anime_id", "episodes", ["anime_id"])

    op.create_table(
        "historico_assistindo",
        _uuid_pk(),
        sa.Column("usuario_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("episodio_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("episodes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tempo_parada", sa.Integer(), nullable=False, server_default="0"),
        *_timestamps(),
        sa.UniqueConstraint("usuario_id", "episodio_id", name="uq_historico_usuario_episodio"),
    )

    op.create_table(
        "comentarios",
        _uuid_pk(),
        sa.Column("episodio_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("episodes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("usuario_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("texto", sa.Text(), nullable=False),
        sa.Column("moderation_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("aprovado_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("moderado_por", postgresql.UUID(as_uuid=True), sa.ForeignKey("usuarios.id"), nullable=True),
        *_timestamps(),
        sa.CheckConstraint("moderation_status IN ('pending', 'approved', 'rejected')", name="ck_comentarios_moderation_status"),
    )
    op.create_index("ix_comentarios_episodio_id", "comentarios", ["episodio_id"])
    op.create_index("ix_comentarios_usuario_id", "comentarios", ["usuario_id"])
    op.create_index("ix_comentarios_moderation_status", "comentarios", ["moderation_status"])

    op.create_table(
        "revoked_tokens",
        _uuid_pk(),
        sa.Column("jti", sa.String(128), nullable=False),
        sa.Column("token_type", sa.String(20), nullable=False),
        sa.Column("subject", sa.String(128), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        *_timestamps(),
        sa.UniqueConstraint("jti", name="uq_revoked_tokens_jti"),
        schema=None,
    )
    op.create_index("ix_revoked_tokens_jti", "revoked_tokens", ["jti"], unique=True)
    op.create_index("ix_revoked_tokens_expires_at", "revoked_tokens", ["expires_at"])

    op.create_table(
        "security_event_log",
        _uuid_pk(),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("table_name", sa.String(100), nullable=True),
        sa.Column("operation", sa.String(20), nullable=True),
        sa.Column("executing_user", postgresql.UUID(as_uuid=True), sa.ForeignKey("usuarios.id"), nullable=True),
        sa.Column("query_text", sa.Text(), nullable=True),
        sa.Column("client_addr", sa.String(45), nullable=True),
        sa.Column("details", postgresql.JSONB(), nullable=True),
        sa.Column("previous_hash", sa.String(64), nullable=True),
        sa.Column("event_hash", sa.String(64), nullable=True, unique=True),
        *_timestamps(),
        schema="app_audit",
    )
    op.create_index("ix_security_event_log_event_type", "security_event_log", ["event_type"], schema="app_audit")

    op.create_table(
        "user_changes_log",
        _uuid_pk(),
        sa.Column("table_name", sa.String(100), nullable=False),
        sa.Column("operation", sa.String(20), nullable=False),
        sa.Column("executing_user", postgresql.UUID(as_uuid=True), sa.ForeignKey("usuarios.id"), nullable=True),
        sa.Column("old_row", postgresql.JSONB(), nullable=True),
        sa.Column("new_row", postgresql.JSONB(), nullable=True),
        sa.Column("previous_hash", sa.String(64), nullable=True),
        sa.Column("event_hash", sa.String(64), nullable=True, unique=True),
        *_timestamps(),
        schema="app_audit",
    )



    for table_name in (
        "roles",
        "usuarios",
        "premium_entitlement_redemptions",
        "animes",
        "episodes",
        "historico_assistindo",
        "comentarios",
        "revoked_tokens",
    ):
        op.execute(sa.text(f"""
            CREATE TRIGGER trg_{table_name}_updated_at
            BEFORE UPDATE ON {table_name}
            FOR EACH ROW EXECUTE FUNCTION set_updated_at()
        """))
    for table_name in ("security_event_log", "user_changes_log"):
        op.execute(sa.text(f"""
            CREATE TRIGGER trg_{table_name}_updated_at
            BEFORE UPDATE ON app_audit.{table_name}
            FOR EACH ROW EXECUTE FUNCTION set_updated_at()
        """))


    for name, description in DEFAULT_ROLES.items():
        op.execute(sa.text("""
            INSERT INTO roles (id, name, description, created_at, updated_at)
            VALUES (gen_random_uuid(), :name, :description, now(), now())
            ON CONFLICT (name) DO NOTHING
        """).bindparams(name=name, description=description))


def downgrade() -> None:
    op.drop_table("user_changes_log", schema="app_audit")
    op.drop_index("ix_security_event_log_event_type", table_name="security_event_log", schema="app_audit")
    op.drop_table("security_event_log", schema="app_audit")
    op.drop_index("ix_revoked_tokens_expires_at", table_name="revoked_tokens")
    op.drop_index("ix_revoked_tokens_jti", table_name="revoked_tokens")
    op.drop_table("revoked_tokens")
    op.drop_index("ix_comentarios_moderation_status", table_name="comentarios")
    op.drop_index("ix_comentarios_usuario_id", table_name="comentarios")
    op.drop_index("ix_comentarios_episodio_id", table_name="comentarios")
    op.drop_table("comentarios")
    op.drop_table("historico_assistindo")
    op.drop_index("ix_episodes_anime_id", table_name="episodes")
    op.drop_table("episodes")
    op.drop_index("ix_animes_titulo", table_name="animes")
    op.drop_table("animes")
    op.drop_index("ix_premium_entitlement_redemptions_expires_at", table_name="premium_entitlement_redemptions")
    op.drop_index("ix_premium_entitlement_redemptions_user_id", table_name="premium_entitlement_redemptions")
    op.drop_index("ix_premium_entitlement_redemptions_external_id", table_name="premium_entitlement_redemptions")
    op.drop_index("ix_premium_entitlement_redemptions_provider", table_name="premium_entitlement_redemptions")
    op.drop_table("premium_entitlement_redemptions")
    op.drop_index("ix_usuarios_password_reset_token_hash", table_name="usuarios")
    op.drop_index("ix_usuarios_email_verification_token_hash", table_name="usuarios")
    op.drop_index("ix_usuarios_account_status", table_name="usuarios")
    op.drop_index("ix_usuarios_email_normalized", table_name="usuarios")
    op.drop_table("usuarios")
    op.drop_index("ix_roles_name", table_name="roles")
    op.drop_table("roles")
    postgresql.ENUM(name="anime_status_enum").drop(op.get_bind(), checkfirst=True)
    op.execute("DROP FUNCTION IF EXISTS set_updated_at() CASCADE")
    op.execute("DROP SCHEMA IF EXISTS app_audit CASCADE")
