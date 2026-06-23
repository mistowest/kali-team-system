"""
Anime repository for database operations on anime.
"""

from typing import Optional, List
from app.models.anime_model import Anime
from app.repo.base_repo import BaseRepository

class AnimeRepository(BaseRepository[Anime]):
    """Repository for Anime model."""

    def __init__(self, session):
        super().__init__(session, Anime)

    async def get_by_titulo(self, titulo: str) -> Optional[Anime]:
        """Get anime by title."""
        result = await self.session.execute(
            select(self.model).where(self.model.titulo == titulo)
        )
        return result.scalar_one_or_none()

    async def get_by_status(self, status_disponibilidade: str) -> List[Anime]:
        """Get anime by availability status."""
        result = await self.session.execute(
            select(self.model).where(self.model.status_disponibilidade == status_disponibilidade)
        )
        return result.scalars().all()

    async def search_by_tags(self, tags: List[str]) -> List[Anime]:
        """Search anime by tags (simplified implementation)."""
        # Note: This is a simplified search. In production, you might want to use
        # full-text search or more sophisticated array matching.
        query = select(self.model)
        for tag in tags:
            query = query.where(self.model.tags.contains([tag]))
        result = await self.session.execute(query)
        return result.scalars().all()