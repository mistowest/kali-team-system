"""
User repository for user-specific database operations.
"""
from typing import List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.repo.base_repo import BaseRepository
from app.models.user_model import User


class UserRepository(BaseRepository[User]):
    """
    Repository for User model with user-specific queries.
    """

    def __init__(self, session: AsyncSession):
        """Initialize user repository."""
        super().__init__(User, session)

    async def get_by_email_hash(self, email_hash: str) -> Optional[User]:
        """
        Get user by email hash.

        Args:
            email_hash: Hashed email address

        Returns:
            User | None: Found user or None
        """
        result = await self.session.execute(
            select(User).where(User.email_hash == email_hash)
        )
        return result.scalar_one_or_none()

    async def get_by_role_id(self, role_id: UUID) -> List[User]:
        """
        Get users by role ID.

        Args:
            role_id: Role ID

        Returns:
            List[User]: List of users with the specified role
        """
        result = await self.session.execute(
            select(User).where(User.role_id == role_id)
        )
        return result.scalars().all()

    async def get_by_plan(self, tipo_plano: str) -> List[User]:
        """
        Get users by subscription plan.

        Args:
            tipo_plano: Subscription plan (free or premium)

        Returns:
            List[User]: List of users with the specified plan
        """
        result = await self.session.execute(
            select(User).where(User.tipo_plano == tipo_plano)
        )
        return result.scalars().all()