"""
Episode repository for episode-specific database operations.
"""
from typing import Optional, List
from uuid import UUID

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.repo.base_repo import BaseRepository
from app.models.episode_model import Episode


class EpisodeRepository(BaseRepository[Episode]):
    """
    Repository for Episode model with episode-specific queries.
    """

    def __init__(self, session: AsyncSession):
        """Initialize episode repository."""
        super().__init__(Episode, session)

    async def get_by_anime_and_number(
        self,
        anime_id: UUID,
        numero: int
    ) -> Optional[Episode]:
        """
        Get episode by anime ID and episode number.

        Args:
            anime_id: Anime ID
            numero: Episode number

        Returns:
            Episode | None: Found episode or None
        """
        result = await self.session.execute(
            select(Episode).where(
                and_(
                    Episode.anime_id == anime_id,
                    Episode.numero == numero
                )
            )
        )
        return result.scalar_one_or_none()

    async def get_by_anime(
        self,
        anime_id: UUID,
        skip: int = 0,
        limit: int = 100
    ) -> List[Episode]:
        """
        Get episodes for a specific anime.

        Args:
            anime_id: Anime ID
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List[Episode]: List of episodes for the anime
        """
        result = await self.session.execute(
            select(Episode)
            .where(Episode.anime_id == anime_id)
            .offset(skip)
            .limit(limit)
            .order_by(Episode.numero)
        )
        return result.scalars().all()

    async def get_premium_only(
        self,
        skip: int = 0,
        limit: int = 100
    ) -> List[Episode]:
        """
        Get episodes that are premium only.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List[Episode]: List of premium-only episodes
        """
        result = await self.session.execute(
            select(Episode)
            .where(Episode.premium_only == True)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_free_episodes(
        self,
        skip: int = 0,
        limit: int = 100
    ) -> List[Episode]:
        """
        Get episodes that are free (not premium only).

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List[Episode]: List of free episodes
        """
        result = await self.session.execute(
            select(Episode)
            .where(Episode.premium_only == False)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()