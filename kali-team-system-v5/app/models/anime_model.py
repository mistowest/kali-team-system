"""
Anime model for storing anime series information.
"""
<<<<<<< HEAD:kali-team-system-v5/app/models/anime_model.py
from typing import Optional, List
from sqlalchemy import String, Text, Enum
from sqlalchemy.dialects.postgresql import UUID, ARRAY
=======

import uuid
from sqlalchemy import String, Text, ARRAY
from sqlalchemy.dialects.postgresql import UUID
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/models/anime_model.py
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

class Anime(Base):
    """Anime model - stores anime series information."""

    __tablename__ = "animes"

    titulo: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True
    )

    sinopse: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )

    # Tags for categorization/gender
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(String(50)),
        default=list,
        nullable=False
    )

    # Availability status
    status_disponibilidade: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="available"
    )

    # Table constraints
    __table_args__ = (
        # Note: CHECK constraints for status_disponibilidade would be defined here
        # but we'll handle validation at the service/schema level for simplicity
    )

    def __repr__(self) -> str:
        return f"<Anime(id={self.id!r}, titulo={self.titulo!r}, status_disponibilidade={self.status_disponibilidade!r})>"