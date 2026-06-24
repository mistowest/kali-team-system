"""
User episode history model for tracking watch progress.
"""
<<<<<<< HEAD:kali-team-system-v5/app/models/history_model.py
import uuid
from sqlalchemy import Integer, ForeignKey
=======

import uuid
from sqlalchemy import Integer
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/models/history_model.py
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

class HistoricoAssistindo(Base):
    """User episode history - tracks watch progress for continue-watching feature."""

    __tablename__ = "historico_assistindo"

    # Composite primary key
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        nullable=False
    )

    episodio_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        nullable=False
    )

    # Pause time in seconds (where user left off)
    tempo_parada: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0
    )

    def __repr__(self) -> str:
        return f"<HistoricoAssistindo(usuario_id={self.usuario_id!r}, episodio_id={self.episodio_id!r}, tempo_parada={self.tempo_parada!r})>"