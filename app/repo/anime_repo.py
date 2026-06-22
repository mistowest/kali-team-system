"""
Anime repository for anime-specific database operations.
"""
from typing import Optional, List
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.repo.base_repo import BaseRepository
from app.models.anime_model import Anime


class AnimeRepository(BaseRepository[Anime]):
    """
    Repository for Anime model with anime-specific queries.
    """

    def __init__(self, session: AsyncSession):
        """Initialize anime repository."""
        super().__init__(Anime, session)

    async def get_by_title(self, titulo: str) -> Optional[Anime]:
        """
        Get anime by title (case-insensitive).

        Args:
            titulo: Anime title

        Returns:
            Anime | None: Found anime or None
        """
        result = await self.session.execute(
            select(Anime).where(Anime.titulo.ilike(f"%{titulo}%"))
        )
        return result.scalar_one_or_none()

    async def get_by_status(self, status_disponibilidade: str) -> List[Anime]:
        """
        Get anime by availability status.

        Args:
            status_disponibilidade: Status to filter by

        Returns:
            List[Anime]: List of anime with the specified status
        """
        result = await self.session.execute(
            select(Anime).where(Anime.status_disponibilidade == status_disponibilidade)
        )
        return result.scalars().all()

    async def get_by_tag(self, tag: str) -> List[Anime]:
        """
        Get anime by tag (searches in tags array).

        Args:
            tag: Tag to search for

        Returns:
            List[Anime]: List of anime containing the tag
        """
        result = await self.session.execute(
            select(Anime).where(Anime.tags.contains([tag]))
        )
        return result.scalars().all()