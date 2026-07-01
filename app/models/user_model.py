"""
User model representing application users.
"""
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.role_model import Role


class User(Base):
    """Application user with role and subscription plan."""

    __tablename__ = "usuarios"
    __table_args__ = (
        CheckConstraint("tipo_plano IN ('free', 'premium')", name="ck_usuarios_tipo_plano"),
        CheckConstraint("account_status IN ('active', 'locked', 'suspended', 'deleted')", name="ck_usuarios_account_status"),
    )

    email_normalized: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
        comment="Normalized email lookup value. Do not call this a hash because it is plaintext normalized email.",
    )

    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False, comment="Hashed password")

    role_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("roles.id"), nullable=False, comment="Foreign key to role")

    tipo_plano: Mapped[str] = mapped_column(String(20), nullable=False, default="free", comment="User subscription plan: free or premium")
    plan_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, comment="Premium entitlement expiration; NULL only for free or explicit lifetime premium")

    account_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        server_default="active",
        index=True,
        comment="active, locked, suspended or deleted. locked is an administrative lock, not temporary login lockout",
    )
    failed_login_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    password_changed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_authenticated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, comment="Legacy/reporting timestamp; authorization uses token-scoped auth_time")
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false", comment="Whether strong admin MFA is provisioned for this user")
    mfa_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, comment="Last successful strong-factor verification time for admin step-up checks")
    mfa_totp_secret_enc: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True, comment="Sealed TOTP secret for strong admin MFA")
    mfa_totp_pending_secret_enc: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True, comment="Sealed pending TOTP enrollment secret")
    mfa_enrolled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, comment="Strong MFA enrollment completion timestamp")
    strong_mfa_failed_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    strong_mfa_locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    strong_mfa_last_used_timestep: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    admin_step_up_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, comment="Legacy/reporting timestamp; authorization uses token-scoped admin_step_up_at")
    admin_mfa_challenge_hash: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, index=True)
    admin_mfa_challenge_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    admin_mfa_challenge_requested_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    admin_mfa_challenge_locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    admin_mfa_challenge_session_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    admin_mfa_failed_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    session_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    email_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    email_verification_token_hash: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, index=True)
    email_verification_sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    password_reset_token_hash: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, index=True)
    password_reset_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    role: Mapped["Role"] = relationship("Role", lazy="selectin")

    @property
    def email(self) -> str:
        """Public API alias for the normalized email."""
        return self.email_normalized

    @property
    def role_name(self) -> str | None:
        """Return the loaded role name safely."""
        return self.role.name if getattr(self, "role", None) else None

    @property
    def effective_plan(self) -> str:
        """Return the currently effective plan after expiration checks."""
        if self.tipo_plano != "premium":
            return self.tipo_plano
        if self.plan_expires_at is not None:
            from datetime import timezone
            expires_at = self.plan_expires_at
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if expires_at <= datetime.now(timezone.utc):
                return "free"
        return "premium"

    @property
    def plan_status(self) -> str:
        """Return a reporting-safe subscription state."""
        if self.tipo_plano != "premium":
            return "free"
        if self.plan_expires_at is not None:
            from datetime import timezone
            expires_at = self.plan_expires_at
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if expires_at <= datetime.now(timezone.utc):
                return "expired"
        return "active"
