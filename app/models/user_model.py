"""
User model representing application users.
Stores hashed email for secure lookup and hashed password.
"""
import uuid
from sqlalchemy import String, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.role_model import Role


class User(Base):
    """
    User model for application authentication and authorization.

    Attributes:
        email_hash: Hash of user's email for secure lookup (unique)
        senha_hash: Hashed password using bcrypt
        role_id: Foreign key to role
        tipo_plano: User's subscription plan (free or premium)
        role: Relationship to Role model
    """
    __tablename__ = "usuarios"

    email_hash: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
        comment="Hash of user's email for secure lookup"
    )

    senha_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Hashed password (bcrypt)"
    )

    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("roles.id"),
        nullable=False,
        comment="Foreign key to role"
    )

    tipo_plano: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="free",
        comment="User's subscription plan: free or premium"
    )

    # Relationships
    role: Mapped["Role"] = relationship("Role", lazy="selectin")

    # Reverse relationships (defined in other models)
    # comments: Mapped[List["Comment"]] = relationship("Comment", back_populates="usuario")
    # episodes_watched: Mapped[List["History"]] = relationship("History", back_populates="usuario")
    # audit_logs: Mapped[List["AuditLog"]] = relationship("AuditLog", back_populates="usuario")

    @property
    def email(self) -> str:
        """Compatibility alias for the scaffold, which stores email in email_hash."""
        return self.email_hash
