"""
Role model for storing user roles/permissions.
"""
<<<<<<< HEAD:kali-team-system-v5/app/models/role_model.py
from typing import Optional
=======

import uuid
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/models/role_model.py
from sqlalchemy import String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

class Role(Base):
    """Role model - defines user permissions in the system."""

    __tablename__ = "roles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        index=True
    )
    # Examples: super_admin, content_manager, moderator, premium_user, free_user

    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )

    # Relationship to users (one-to-many)
    # users: Mapped[List["User"]] = relationship(back_populates="role")

    def __repr__(self) -> str:
        return f"<Role(id={self.id!r}, name={self.name!r})>"