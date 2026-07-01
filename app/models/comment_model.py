"""
Comment model representing user comments on episodes.
"""
import uuid
from typing import Optional
from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.episode_model import Episode
from app.models.user_model import User


class Comment(Base):
    """User comment with explicit moderation status."""

    __tablename__ = "comentarios"
    __table_args__ = (
        CheckConstraint("moderation_status IN ('pending', 'approved', 'rejected')", name="ck_comentarios_moderation_status"),
    )

    episodio_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("episodes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Foreign key to episode",
    )

    usuario_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Foreign key to user who made the comment",
    )

    texto: Mapped[str] = mapped_column(Text, nullable=False, comment="Plain comment text. Encode at render time.")

    moderation_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
        server_default="pending",
        index=True,
        comment="pending, approved or rejected",
    )

    aprovado_em: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when comment was approved by moderator",
    )

    moderation_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="Moderator decision reason")

    moderation_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")

    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    deleted_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=True)
    delete_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    deleted_text_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    moderado_por: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("usuarios.id"),
        nullable=True,
        comment="Foreign key to moderator who approved/rejected the comment",
    )

    episodio: Mapped["Episode"] = relationship("Episode", foreign_keys=[episodio_id], lazy="selectin")
    usuario: Mapped["User"] = relationship("User", foreign_keys=[usuario_id], lazy="selectin")
    moderador: Mapped[Optional["User"]] = relationship("User", foreign_keys=[moderado_por], lazy="selectin")
    deleter: Mapped[Optional["User"]] = relationship("User", foreign_keys=[deleted_by], lazy="selectin")
