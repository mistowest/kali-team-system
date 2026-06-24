"""
Comment model representing user comments on episodes.
"""
import uuid
from typing import Optional
from datetime import datetime
from sqlalchemy import Text, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.episode_model import Episode
from app.models.user_model import User


class Comment(Base):
    """
    Comment model for user comments on episodes.

    Attributes:
        episodio_id: Foreign key to episode
        usuario_id: Foreign key to user who made the comment
        texto: Comment text (sanitized before storage)
        aprovado_em: Timestamp when comment was approved (nullable)
        moderado_por: Foreign key to moderator who approved the comment (nullable)
    """
    __tablename__ = "comentarios"

    episodio_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("episodes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Foreign key to episode"
    )

    usuario_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Foreign key to user who made the comment"
    )

    texto: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Comment text (sanitized before persistence)"
    )

    aprovado_em: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when comment was approved by moderator"
    )

    moderado_por: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("usuarios.id"),
        nullable=True,
        comment="Foreign key to moderator who approved the comment"
    )

    # Relationships
    episodio: Mapped["Episode"] = relationship(
        "Episode",
        foreign_keys=[episodio_id],
        lazy="selectin"
    )
    usuario: Mapped["User"] = relationship(
        "User",
        foreign_keys=[usuario_id],
        lazy="selectin"
    )
    moderador: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[moderado_por],
        lazy="selectin"
    )