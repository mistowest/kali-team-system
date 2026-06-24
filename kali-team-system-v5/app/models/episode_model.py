"""
Episode model for storing individual episodes of anime series.
"""
<<<<<<< HEAD:kali-team-system-v5/app/models/episode_model.py
import uuid
from typing import Optional, List
from sqlalchemy import Integer, String, Text, Boolean, ForeignKey
=======

import uuid
from sqlalchemy import Integer, Boolean, Text
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/models/episode_model.py
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

class Episode(Base):
    """Episode model - stores individual episodes."""

    __tablename__ = "episodes"

    # Foreign key to anime
    anime_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True
    )

    # Episode number within the anime
    numero: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    # Protected media URL (never exposed directly in API)
    url_midia_protegida: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    # Thumbnail URL for preview
    thumbnail_url: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        default="https://calangotube.internal/default-thumbnail.png"
    )

    # Whether episode is premium-only
    premium_only: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )

    # Table constraints
    __table_args__ = (
        # Unique constraint: one episode number per anime
        {'sqlite_on_conflict_abort': True},  # For SQLite compatibility
        # In PostgreSQL: UniqueConstraint('anime_id', 'numero', name='uq_anime_numero')
    )

    def __repr__(self) -> str:
        return f"<Episode(id={self.id!r}, anime_id={self.anime_id!r}, numero={self.numero}, premium_only={self.premium_only!r})>"