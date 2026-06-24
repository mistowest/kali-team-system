"""
Role model defining user permissions and access levels.
"""
from typing import Optional
from sqlalchemy import String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Role(Base):
    """
    Role model for RBAC (Role-Based Access Control).

    Defines different user roles with specific permissions:
    - super_admin: Full access including audit and user management
    - content_manager: Can create/edit/delete anime and episodes
    - moderator: Can approve/reject/delete comments
    - premium_user: Can watch all content (free and premium)
    - free_user: Can only watch free content

    Attributes:
        name: Role name (unique)
        description: Human-readable description of the role
    """
    __tablename__ = "roles"

    name: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
        comment="Role name (e.g., super_admin, content_manager, etc.)"
    )

    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Description of role permissions"
    )

    # Relationships (defined in other models to avoid circular imports)
    # users: Mapped[List["User"]] = relationship("User", back_populates="role")