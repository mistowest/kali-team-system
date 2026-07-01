"""Premium entitlement redemption model."""
from __future__ import annotations

import uuid
from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.user_model import User


class PremiumEntitlementRedemption(Base):
    """Records one-time use of a signed premium entitlement."""

    __tablename__ = "premium_entitlement_redemptions"
    __table_args__ = (
        UniqueConstraint("provider", "external_id", name="uq_premium_entitlement_provider_external"),
        UniqueConstraint("reference_hash", name="uq_premium_entitlement_reference_hash"),
    )

    provider: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    external_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    plan: Mapped[str] = mapped_column(String(20), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    reference_hash: Mapped[str] = mapped_column(String(64), nullable=False)

    user: Mapped["User"] = relationship("User", lazy="selectin")
