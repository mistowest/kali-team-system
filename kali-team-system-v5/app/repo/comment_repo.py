"""
Comment repository for database operations on comments.
"""

from typing import Optional, List
<<<<<<< HEAD:kali-team-system-v5/app/repo/comment_repo.py
from uuid import UUID

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

=======
from app.models.comment_model import Comentario
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/repo/comment_repo.py
from app.repo.base_repo import BaseRepository

class CommentRepository(BaseRepository[Comentario]):
    """Repository for Comment model."""

    def __init__(self, session):
        super().__init__(session, Comentario)

    async def get_by_episodio_id(self, episodio_id: str) -> List[Comentario]:
        """Get all comments for an episode."""
        result = await self.session.execute(
<<<<<<< HEAD:kali-team-system-v5/app/repo/comment_repo.py
            select(Comment)
            .where(Comment.episodio_id == episodio_id)
            .offset(skip)
            .limit(limit)
            .order_by(Comment.created_at.desc())
=======
            select(self.model)
            .where(self.model.episodio_id == episodio_id)
            .order_by(self.model.criado_em.desc())
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/repo/comment_repo.py
        )
        return result.scalars().all()

    async def get_by_usuario_id(self, usuario_id: str) -> List[Comentario]:
        """Get all comments by a user."""
        result = await self.session.execute(
<<<<<<< HEAD:kali-team-system-v5/app/repo/comment_repo.py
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
=======
            select(self.model)
            .where(self.model.usuario_id == usuario_id)
            .order_by(self.model.criado_em.desc())
        )
        return result.scalars().all()

    async def get_approved_comments(self, episodio_id: str) -> List[Comentario]:
        """Get approved comments for an episode."""
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/repo/comment_repo.py
        result = await self.session.execute(
            select(self.model)
            .where(
                (self.model.episodio_id == episodio_id) &
                (self.model.aprovado_em.is_not(None))
            )
<<<<<<< HEAD:kali-team-system-v5/app/repo/comment_repo.py
            .offset(skip)
            .limit(limit)
            .order_by(Comment.created_at.desc())
=======
            .order_by(self.model.criado_em.desc())
        )
        return result.scalars().all()

    async def get_pending_moderation(self) -> List[Comentario]:
        """Get comments pending moderation."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.aprovado_em.is_(None))
            .order_by(self.model.criado_em.desc())
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/repo/comment_repo.py
        )
        return result.scalars().all()