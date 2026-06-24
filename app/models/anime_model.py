"""
Anime model representing anime series/shows.
"""
from typing import Optional, List
from sqlalchemy import String, Text, Enum
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Anime(Base):
    """
    Anime model representing a series or show.

    Attributes:
        titulo: Title of the anime
        sinopse: Summary/description of the anime
        tags: Array of tags for categorization
        status_disponibilidade: Availability status
    """
    __tablename__ = "animes"

    titulo: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
        comment="Title of the anime"
    )

    sinopse: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Summary or description of the anime"
    )

    tags: Mapped[Optional[list[str]]] = mapped_column(
        ARRAY(String(50)),
        nullable=True,
        comment="Tags for categorization and search"
    )

    status_disponibilidade: Mapped[str] = mapped_column(
        Enum("available", "coming_soon", "unavailable", name="anime_status_enum"),
        nullable=False,
        default="available",
        comment="Availability status of the anime"
    )

    # Relationships (defined in other models to avoid circular imports)
    # episodes: Mapped[List["Episode"]] = relationship("Episode", back_populates="anime", cascade="all, delete-orphan")