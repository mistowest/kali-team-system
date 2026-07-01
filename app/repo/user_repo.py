"""
User repository for user-specific database operations.
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.repo.base_repo import BaseRepository
from app.models.user_model import User


class UserRepository(BaseRepository[User]):
    """Repository for User model."""

    def __init__(self, session: AsyncSession):
        super().__init__(User, session)

    async def get_by_email(self, email_normalized: str) -> Optional[User]:
        result = await self.session.execute(select(User).where(User.email_normalized == email_normalized))
        return result.scalar_one_or_none()

    async def get_by_email_for_update(self, email_normalized: str) -> Optional[User]:
        result = await self.session.execute(select(User).where(User.email_normalized == email_normalized).with_for_update())
        return result.scalar_one_or_none()

    async def get_for_update(self, user_id: UUID) -> Optional[User]:
        result = await self.session.execute(select(User).where(User.id == user_id).with_for_update())
        return result.scalar_one_or_none()

    async def get_by_token_hash(self, column_name: str, token_hash: str) -> Optional[User]:
        if column_name not in {"email_verification_token_hash", "password_reset_token_hash"}:
            raise ValueError("Unsupported token hash column")
        column = getattr(User, column_name)
        result = await self.session.execute(select(User).where(column == token_hash).with_for_update())
        return result.scalar_one_or_none()

    async def record_failed_login_atomic(self, user_id: UUID, max_failures: int, locked_until: datetime) -> tuple[int, bool]:
        user = await self.get_for_update(user_id)
        if not user:
            return 0, False
        next_count = int(user.failed_login_count or 0) + 1
        updates: dict = {"failed_login_count": next_count}
        locked = next_count >= max_failures
        if locked:
            updates.update({"locked_until": locked_until})
        await self.session.execute(update(User).where(User.id == user_id).values(**updates))
        await self.session.flush()
        return next_count, locked

    async def get_by_role_id(self, role_id: UUID, skip: int = 0, limit: int = 100) -> List[User]:
        result = await self.session.execute(select(User).where(User.role_id == role_id).order_by(User.id).offset(skip).limit(limit))
        return result.scalars().all()

    async def count_by_role_id(self, role_id: UUID) -> int:
        result = await self.session.execute(select(func.count()).select_from(User).where(User.role_id == role_id))
        return int(result.scalar_one())

    async def lock_users_by_role_id(self, role_id: UUID) -> list[User]:
        result = await self.session.execute(select(User).where(User.role_id == role_id).with_for_update())
        return list(result.scalars().all())

    async def get_by_plan(self, tipo_plano: str, skip: int = 0, limit: int = 100) -> List[User]:
        query = select(User)
        if tipo_plano == "premium":
            query = query.where(
                User.tipo_plano == "premium",
                or_(User.plan_expires_at.is_(None), User.plan_expires_at > func.now()),
            )
        elif tipo_plano == "free":
            query = query.where(
                or_(
                    User.tipo_plano == "free",
                    (User.tipo_plano == "premium") & (User.plan_expires_at.is_not(None)) & (User.plan_expires_at <= func.now()),
                )
            )
        else:
            query = query.where(User.tipo_plano == tipo_plano)
        result = await self.session.execute(query.order_by(User.id).offset(skip).limit(limit))
        return result.scalars().all()
