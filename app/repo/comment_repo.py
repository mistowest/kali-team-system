"""
Comment repository for comment-specific database operations.
"""
from typing import List
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.comment_model import Comment
from app.repo.base_repo import BaseRepository


class CommentRepository(BaseRepository[Comment]):
    """Repository for Comment model."""

    def __init__(self, session: AsyncSession):
        super().__init__(Comment, session)

    async def get_for_update(self, comment_id: UUID) -> Comment | None:
        result = await self.session.execute(select(Comment).where(Comment.id == comment_id).with_for_update())
        return result.scalar_one_or_none()

    async def get_by_episode(self, episodio_id: UUID, skip: int = 0, limit: int = 100) -> List[Comment]:
        result = await self.session.execute(
            select(Comment)
            .where(Comment.episodio_id == episodio_id, Comment.deleted_at.is_(None))
            .order_by(Comment.created_at.desc(), Comment.id)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_approved_comments(self, episodio_id: UUID, skip: int = 0, limit: int = 100) -> List[Comment]:
        result = await self.session.execute(
            select(Comment)
            .where(Comment.episodio_id == episodio_id, Comment.moderation_status == "approved", Comment.deleted_at.is_(None))
            .order_by(Comment.created_at.desc(), Comment.id)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_by_user(self, usuario_id: UUID, skip: int = 0, limit: int = 100) -> List[Comment]:
        result = await self.session.execute(
            select(Comment)
            .where(Comment.usuario_id == usuario_id, Comment.deleted_at.is_(None))
            .order_by(Comment.created_at.desc(), Comment.id)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def soft_delete(self, comment_id: UUID, values: dict) -> bool:
        result = await self.session.execute(
            update(Comment)
            .where(Comment.id == comment_id, Comment.deleted_at.is_(None))
            .values(**values)
        )
        await self.session.flush()
        return bool(result.rowcount and result.rowcount > 0)
