"""
Episode repository for database operations on episodes.
"""

from typing import Optional, List
from app.models.episode_model import Episode
from app.repo.base_repo import BaseRepository

class EpisodeRepository(BaseRepository[Episode]):
    """Repository for Episode model."""

    def __init__(self, session):
        super().__init__(session, Episode)

    async def get_by_anime_id(self, anime_id: str) -> List[Episode]:
        """Get all episodes for an anime."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.anime_id == anime_id)
            .order_by(self.model.numero)
        )
        return result.scalars().all()

    async def get_by_anime_and_numero(self, anime_id: str, numero: int) -> Optional[Episode]:
        """Get specific episode by anime ID and episode number."""
        result = await self.session.execute(
            select(self.model)
            .where(
                (self.model.anime_id == anime_id) &
                (self.model.numero == numero)
            )
        )
        return result.scalar_one_or_none()

    async def get_premium_episodes(self) -> List[Episode]:
        """Get all premium-only episodes."""
        result = await self.session.execute(
            select(self.model).where(self.model.premium_only == True)
        )
        return result.scalars().all()

    async def get_free_episodes(self) -> List[Episode]:
        """Get all free episodes."""
        result = await self.session.execute(
            select(self.model).where(self.model.premium_only == False)
        )
        return result.scalars().all()