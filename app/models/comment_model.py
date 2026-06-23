"""
Comment model for storing user comments on episodes.
"""

import uuid
from sqlalchemy import Text, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

class Comentario(Base):
    """Comment model - stores user comments on episodes."""

    __tablename__ = "comentarios"

    # Foreign keys
    episodio_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True
    )

    usuario_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True
    )

    # Comment text (will be sanitized before persistence)
    texto: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    # Moderation fields
    aprovado_em: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    moderado_por: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        nullable=True
    )

    # Table constraints
    __table_args__ = (
        # Foreign key constraints with CASCADE delete
        # In PostgreSQL these would be defined explicitly
    )

    def __repr__(self) -> str:
        return f"<Comentario(id={self.id!r}, episodio_id={self.episodio_id!r}, usuario_id={self.usuario_id!r})>"