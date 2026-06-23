"""
User model for storing application users.
"""

import uuid
from sqlalchemy import String, Boolean, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

class User(Base):
    """User model - stores user account information."""

    __tablename__ = "usuarios"

    # Email hash for secure lookup (not reversible)
    email_hash: Mapped[str] = mapped_column(
        String(128),
        unique=True,
        nullable=False,
        index=True
    )

    # Password hash (bcrypt)
    senha_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    # Foreign key to role
    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False
    )

    # User plan type
    tipo_plano: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="free"
    )

    # Table constraints
    __table_args__ = (
        CheckConstraint("tipo_plano IN ('free', 'premium')", name="check_tipo_plano"),
    )

    # Relationships
    # role: Mapped["Role"] = relationship(back_populates="users")
    # historico_assistindo: Mapped[List["HistoricoAssistindo"]] = relationship(back_populates="usuario")
    # comentarios: Mapped[List["Comentario"]] = relationship(back_populates="usuario")

    def __repr__(self) -> str:
        return f"<User(id={self.id!r}, email_hash={self.email_hash!r}, tipo_plano={self.tipo_plano!r})>"