"""
User service handling user-related business logic.
"""
from typing import List, Optional
from uuid import UUID

from app.repo.user_repo import UserRepository
from app.models.user_model import User
from app.repo.audit_repo import AuditRepository


class UserService:
    """
    Service for user-related business logic.

    Handles:
    - User profile management
    - Subscription plan changes
    - Role management
    - Audit logging for user operations
    """

    def __init__(
        self,
        user_repo: UserRepository,
        audit_repo: AuditRepository
    ):
        """
        Initialize user service.

        Args:
            user_repo: User repository instance
            audit_repo: Audit repository instance
        """
        self.user_repo = user_repo
        self.audit_repo = audit_repo

    async def get_user(self, user_id: UUID) -> Optional[User]:
        """
        Get user by ID.

        Args:
            user_id: User ID

        Returns:
            User | None: Found user or None
        """
        return await self.user_repo.get(user_id)

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email.

        Args:
            email: Email address

        Returns:
            User | None: Found user or None
        """
        # In real implementation, we would hash email for lookup
        # This is a simplified version for the scaffold
        return await self.user_repo.get_by_email_hash(email)

    async def get_users(
        self,
        skip: int = 0,
        limit: int = 100,
        tipo_plano: Optional[str] = None
    ) -> List[User]:
        """
        Get multiple users with optional filtering.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            tipo_plano: Optional subscription plan filter

        Returns:
            List[User]: List of users
        """
        if tipo_plano:
            return await self.user_repo.get_by_plan(tipo_plano)
        return await self.user_repo.get_multi(skip=skip, limit=limit)


    async def get_users_by_plan(
        self,
        tipo_plano: str,
        skip: int = 0,
        limit: int = 100
    ) -> List[User]:
        """Get users by subscription plan with simple pagination."""
        users = await self.user_repo.get_by_plan(tipo_plano)
        return users[skip:skip + limit]

    async def update_user_plan(
        self,
        user_id: UUID,
        novo_plano: str
    ) -> Optional[User]:
        """
        Update user's subscription plan.

        Args:
            user_id: User ID
            novo_plano: New subscription plan (free or premium)

        Returns:
            User | None: Updated user or None if not found
        """
        user_data = {"tipo_plano": novo_plano}
        user = await self.user_repo.update(user_id, user_data)

        # Log plan change
        # if user:
        #     await self.audit_repo.log_security_event(
        #         event_type="user_plan_changed",
        #         severity="medium",
        #         executing_user=user_id,  # Would be the requesting user in real implementation
        #         details={
        #             "user_id": str(user_id),
        #             "old_plan": "unknown",  # Would need to fetch previous value
        #             "new_plan": novo_plano
        #         }
        #     )

        return user

    async def update_user_role(
        self,
        user_id: UUID,
        role_id: UUID
    ) -> Optional[User]:
        """
        Update user's role.

        Args:
            user_id: User ID
            role_id: New role ID

        Returns:
            User | None: Updated user or None if not found
        """
        user_data = {"role_id": role_id}
        user = await self.user_repo.update(user_id, user_data)

        # Log role change
        # if user:
        #     await self.audit_repo.log_security_event(
        #         event_type="user_role_changed",
        #         severity="high",
        #         executing_user=user_id,  # Would be the requesting user (admin) in real implementation
        #         details={
        #             "user_id": str(user_id),
        #             "old_role_id": "unknown",  # Would need to fetch previous value
        #             "new_role_id": str(role_id)
        #         }
        #     )

        return user