"""
Episode model representing individual episodes of anime series.
"""
import uuid
from typing import Optional, List
from sqlalchemy import Integer, String, Text, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.anime_model import Anime


class Episode(Base):
    """
    Episode model representing a single episode of an anime.

    Attributes:
        anime_id: Foreign key to anime
        numero: Episode number within the anime
        url_midia_protegida: Protected URL to media file (never exposed directly)
        premium_only: Whether episode requires premium subscription
    """
    __tablename__ = "episodes"

    anime_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("animes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Foreign key to anime"
    )

    numero: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Episode number within the anime"
    )

    url_midia_protegida: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="Protected URL to media file (never exposed directly in API)"
    )

    premium_only: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether episode requires premium subscription"
    )

    # Constraints
    __table_args__ = (
        # Ensure unique episode number per anime
        {'sqlite_autoincrement': True},
    )

    # Relationships
    anime: Mapped["Anime"] = relationship("Anime", lazy="selectin")

    # Reverse relationships (defined in other models)
    # comments: Mapped[List["Comment"]] = relationship("Comment", back_populates="episodio")
    # history: Mapped[List["History"]] = relationship("History", back_populates="episodio")