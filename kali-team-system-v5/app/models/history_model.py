"""
User history model tracking what episodes users have watched.
"""
import uuid
from sqlalchemy import Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.anime_model import Anime
from app.models.episode_model import Episode
from app.models.user_model import User


class History(Base):
    """
    History model tracking user's watching progress.

    Uses composite primary key (usuario_id, episodio_id) to track
    each user's progress on each episode.

    Attributes:
        usuario_id: Foreign key to user
        episodio_id: Foreign key to episode
        tempo_parada: Last watched position in seconds
    """
    __tablename__ = "historico_assistindo"

    usuario_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
        comment="Foreign key to user"
    )

    episodio_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("episodes.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
        comment="Foreign key to episode"
    )

    tempo_parada: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Last watched position in seconds (for 'continue watching')"
    )

    # Relationships
    usuario: Mapped["User"] = relationship("User", lazy="selectin")
    episodio: Mapped["Episode"] = relationship("Episode", lazy="selectin")