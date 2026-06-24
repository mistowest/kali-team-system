"""
Comment repository for comment-specific database operations.
"""
from typing import Optional, List
from uuid import UUID

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.repo.base_repo import BaseRepository
from app.models.comment_model import Comment


class CommentRepository(BaseRepository[Comment]):
    """
    Repository for Comment model with comment-specific queries.
    """

    def __init__(self, session: AsyncSession):
        """Initialize comment repository."""
        super().__init__(Comment, session)

    async def get_by_episode(
        self,
        episodio_id: UUID,
        skip: int = 0,
        limit: int = 100
    ) -> List[Comment]:
        """
        Get comments for a specific episode.

        Args:
            episodio_id: Episode ID
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List[Comment]: List of comments for the episode
        """
        result = await self.session.execute(
            select(Comment)
            .where(Comment.episodio_id == episodio_id)
            .offset(skip)
            .limit(limit)
            .order_by(Comment.created_at.desc())
        )
        return result.scalars().all()

    async def get_by_user(
        self,
        usuario_id: UUID,
        skip: int = 0,
        limit: int = 100
    ) -> List[Comment]:
        """
        Get comments made by a specific user.

        Args:
            usuario_id: User ID
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List[Comment]: List of comments made by the user
        """
        result = await self.session.execute(
            select(Comment)
            .where(Comment.usuario_id == usuario_id)
            .offset(skip)
            .limit(limit)
            .order_by(Comment.created_at.desc())
        )
        return result.scalars().all()

    async def get_approved_comments(
        self,
        episodio_id: UUID,
        skip: int = 0,
        limit: int = 100
    ) -> List[Comment]:
        """
        Get approved comments for an episode.

        Args:
            episodio_id: Episode ID
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List[Comment]: List of approved comments for the episode
        """
        result = await self.session.execute(
            select(Comment)
            .where(
                and_(
                    Comment.episodio_id == episodio_id,
                    Comment.aprovado_em.is_not(None)
                )
            )
            .offset(skip)
            .limit(limit)
            .order_by(Comment.created_at.desc())
        )
        return result.scalars().all()