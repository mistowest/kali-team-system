"""
Episode model representing individual episodes of anime series.
"""
import uuid
from sqlalchemy import Boolean, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.anime_model import Anime


class Episode(Base):
    """Single episode with protected internal media URL."""

    __tablename__ = "episodes"
    __table_args__ = (
        UniqueConstraint("anime_id", "numero", name="uq_episodes_anime_numero"),
        {"sqlite_autoincrement": True},
    )

    anime_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("animes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Foreign key to anime",
    )

    numero: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Episode number within the anime",
    )

    url_midia_protegida: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="Protected media URL or storage key. Never expose in public API responses.",
    )

    premium_only: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether episode requires premium subscription",
    )

    anime: Mapped["Anime"] = relationship("Anime", lazy="selectin")
