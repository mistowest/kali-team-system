"""
Comment repository for database operations on comments.
"""

from typing import Optional, List
from app.models.comment_model import Comentario
from app.repo.base_repo import BaseRepository

class CommentRepository(BaseRepository[Comentario]):
    """Repository for Comment model."""

    def __init__(self, session):
        super().__init__(session, Comentario)

    async def get_by_episodio_id(self, episodio_id: str) -> List[Comentario]:
        """Get all comments for an episode."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.episodio_id == episodio_id)
            .order_by(self.model.criado_em.desc())
        )
        return result.scalars().all()

    async def get_by_usuario_id(self, usuario_id: str) -> List[Comentario]:
        """Get all comments by a user."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.usuario_id == usuario_id)
            .order_by(self.model.criado_em.desc())
        )
        return result.scalars().all()

    async def get_approved_comments(self, episodio_id: str) -> List[Comentario]:
        """Get approved comments for an episode."""
        result = await self.session.execute(
            select(self.model)
            .where(
                (self.model.episodio_id == episodio_id) &
                (self.model.aprovado_em.is_not(None))
            )
            .order_by(self.model.criado_em.desc())
        )
        return result.scalars().all()

    async def get_pending_moderation(self) -> List[Comentario]:
        """Get comments pending moderation."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.aprovado_em.is_(None))
            .order_by(self.model.criado_em.desc())
        )
        return result.scalars().all()