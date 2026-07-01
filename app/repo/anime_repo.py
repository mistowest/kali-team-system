"""
Anime repository for anime-specific database operations.
"""
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.anime_model import Anime
from app.repo.base_repo import BaseRepository


class AnimeRepository(BaseRepository[Anime]):
    """Repository for Anime model."""

    def __init__(self, session: AsyncSession):
        super().__init__(Anime, session)

    @staticmethod
    def _escape_like(value: str) -> str:
        return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

    async def get_by_title(self, titulo: str) -> Optional[Anime]:
        safe_title = self._escape_like(titulo.strip())
        result = await self.session.execute(
            select(Anime).where(Anime.titulo.ilike(f"%{safe_title}%", escape="\\")).order_by(Anime.id).limit(1)
        )
        return result.scalar_one_or_none()

    async def get_by_status(self, status_disponibilidade: str, skip: int = 0, limit: int = 100) -> List[Anime]:
        result = await self.session.execute(
            select(Anime)
            .where(Anime.status_disponibilidade == status_disponibilidade)
            .order_by(Anime.id)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_by_tag(self, tag: str, skip: int = 0, limit: int = 100) -> List[Anime]:
        result = await self.session.execute(
            select(Anime).where(Anime.tags.contains([tag])).order_by(Anime.id).offset(skip).limit(limit)
        )
        return result.scalars().all()
