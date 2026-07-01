"""
Episode repository for episode-specific database operations.
"""
from typing import List, Optional
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.anime_model import Anime
from app.models.episode_model import Episode
from app.repo.base_repo import BaseRepository


class EpisodeRepository(BaseRepository[Episode]):
    """Repository for Episode model."""

    def __init__(self, session: AsyncSession):
        super().__init__(Episode, session)

    async def get_by_anime_and_number(self, anime_id: UUID, numero: int) -> Optional[Episode]:
        result = await self.session.execute(
            select(Episode).where(and_(Episode.anime_id == anime_id, Episode.numero == numero))
        )
        return result.scalar_one_or_none()

    async def get_available(self, id: UUID) -> Optional[Episode]:
        result = await self.session.execute(
            select(Episode)
            .join(Episode.anime)
            .where(Episode.id == id, Anime.status_disponibilidade == "available")
        )
        return result.scalar_one_or_none()

    async def get_by_anime(self, anime_id: UUID, skip: int = 0, limit: int = 100, available_only: bool = True) -> List[Episode]:
        stmt = select(Episode).where(Episode.anime_id == anime_id)
        if available_only:
            stmt = stmt.join(Episode.anime).where(Anime.status_disponibilidade == "available")
        result = await self.session.execute(stmt.order_by(Episode.numero, Episode.id).offset(skip).limit(limit))
        return result.scalars().all()

    async def get_public_episodes(self, skip: int = 0, limit: int = 100) -> List[Episode]:
        result = await self.session.execute(
            select(Episode)
            .join(Episode.anime)
            .where(Anime.status_disponibilidade == "available")
            .order_by(Episode.id)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_premium_only(self, skip: int = 0, limit: int = 100) -> List[Episode]:
        result = await self.session.execute(
            select(Episode)
            .join(Episode.anime)
            .where(Episode.premium_only.is_(True), Anime.status_disponibilidade == "available")
            .order_by(Episode.id)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_free_episodes(self, skip: int = 0, limit: int = 100) -> List[Episode]:
        result = await self.session.execute(
            select(Episode)
            .join(Episode.anime)
            .where(Episode.premium_only.is_(False), Anime.status_disponibilidade == "available")
            .order_by(Episode.id)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()
