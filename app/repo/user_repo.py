"""
User repository for database operations on users.
"""

from typing import Optional
from app.models.user_model import User
from app.repo.base_repo import BaseRepository

class UserRepository(BaseRepository[User]):
    """Repository for User model."""

    def __init__(self, session):
        super().__init__(session, User)

    async def get_by_email_hash(self, email_hash: str) -> Optional[User]:
        """Get user by email hash."""
        result = await self.session.execute(
            select(self.model).where(self.model.email_hash == email_hash)
        )
        return result.scalar_one_or_none()

    async def get_by_role_id(self, role_id: str) -> list[User]:
        """Get users by role ID."""
        result = await self.session.execute(
            select(self.model).where(self.model.role_id == role_id)
        )
        return result.scalars().all()

    async def get_by_tipo_plano(self, tipo_plano: str) -> list[User]:
        """Get users by plan type."""
        result = await self.session.execute(
            select(self.model).where(self.model.tipo_plano == tipo_plano)
        )
        return result.scalars().all()