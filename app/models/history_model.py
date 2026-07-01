"""
User history model tracking what episodes users have watched.
"""
import uuid
from sqlalchemy import ForeignKey, Integer, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.episode_model import Episode
from app.models.user_model import User


class History(Base):
    """Watching-progress row for one user and one episode."""

    __tablename__ = "historico_assistindo"
    __table_args__ = (UniqueConstraint("usuario_id", "episodio_id", name="uq_historico_usuario_episodio"),)

    usuario_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    episodio_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("episodes.id", ondelete="CASCADE"), nullable=False, index=True)
    tempo_parada: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="Last watched position in seconds")

    usuario: Mapped["User"] = relationship("User", lazy="selectin")
    episodio: Mapped["Episode"] = relationship("Episode", lazy="selectin")
