"""
Anime service handling anime-related business logic.
"""
from typing import List, Optional
from uuid import UUID

from app.repo.anime_repo import AnimeRepository
from app.models.anime_model import Anime
from app.repo.audit_repo import AuditRepository
from app.repo.episode_repo import EpisodeRepository
from app.models.episode_model import Episode


class AnimeService:
    """
    Service for anime-related business logic.

    Handles:
    - Anime creation, retrieval, update, deletion
    - Search and filtering operations
    - Business rules for anime management
    - Audit logging for anime operations
    """

    def __init__(
        self,
        anime_repo: AnimeRepository,
        audit_repo: AuditRepository
    ):
        """
        Initialize anime service.

        Args:
            anime_repo: Anime repository instance
            audit_repo: Audit repository instance
        """
        self.anime_repo = anime_repo
        self.audit_repo = audit_repo

    async def create_anime(self, anime_data: dict) -> Anime:
        """
        Create a new anime.

        Args:
            anime_data: Dictionary containing anime attributes

        Returns:
            Anime: Created anime object
        """
        anime = await self.anime_repo.create(anime_data)

        # Log anime creation
        # In real implementation, we would get user_id from context
        # await self.audit_repo.log_security_event(
        #     event_type="anime_created",
        #     severity="low",
        #     executing_user=user_id,
        #     details={"anime_id": str(anime.id), "titulo": anime.titulo}
        # )

        return anime

    async def get_anime(self, anime_id: UUID) -> Optional[Anime]:
        """
        Get anime by ID.

        Args:
            anime_id: Anime ID

        Returns:
            Anime | None: Found anime or None
        """
        return await self.anime_repo.get(anime_id)

    async def get_anime_by_title(self, titulo: str) -> Optional[Anime]:
        """
        Get anime by title.

        Args:
            titulo: Anime title to search for

        Returns:
            Anime | None: Found anime or None
        """
        return await self.anime_repo.get_by_title(titulo)

    async def get_animes(
        self,
        skip: int = 0,
        limit: int = 100,
        status: Optional[str] = None
    ) -> List[Anime]:
        """
        Get multiple anime with optional filtering.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            status: Optional status filter

        Returns:
            List[Anime]: List of anime
        """
        if status:
            return await self.anime_repo.get_by_status(status)
        return await self.anime_repo.get_multi(skip=skip, limit=limit)

    async def update_anime(
        self,
        anime_id: UUID,
        anime_data: dict
    ) -> Optional[Anime]:
        """
        Update an existing anime.

        Args:
            anime_id: Anime ID
            anime_data: Dictionary of fields to update

        Returns:
            Anime | None: Updated anime or None if not found
        """
        anime = await self.anime_repo.update(anime_id, anime_data)

        # Log anime update
        # if anime:
        #     await self.audit_repo.log_security_event(
        #         event_type="anime_updated",
        #         severity="low",
        #         executing_user=user_id,
        #         details={"anime_id": str(anime.id), "changes": anime_data}
        #     )

        return anime

    async def delete_anime(self, anime_id: UUID) -> bool:
        """
        Delete an anime.

        Args:
            anime_id: Anime ID

        Returns:
            bool: True if deleted, False if not found
        """
        result = await self.anime_repo.delete(anime_id)

        # Log anime deletion
        # if result:
        #     await self.audit_repo.log_security_event(
        #         event_type="anime_deleted",
        #         severity="medium",
        #         executing_user=user_id,
        #         details={"anime_id": str(anime_id)}
        #     )

        return result


    async def get_episodes_by_anime(
        self,
        anime_id: UUID | str,
        skip: int = 0,
        limit: int = 100
    ) -> List[Episode]:
        """Get episodes for a specific anime using the same database session."""
        if isinstance(anime_id, str):
            anime_id = UUID(anime_id)
        episode_repo = EpisodeRepository(self.anime_repo.session)
        return await episode_repo.get_by_anime(anime_id, skip=skip, limit=limit)

    async def search_anime_by_tag(self, tag: str) -> List[Anime]:
        """
        Search anime by tag.

        Args:
            tag: Tag to search for

        Returns:
            List[Anime]: List of anime containing the tag
        """
        return await self.anime_repo.get_by_tag(tag)