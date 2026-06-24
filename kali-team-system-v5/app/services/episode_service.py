"""
Episode service handling episode-related business logic.
"""
from typing import List, Optional
from uuid import UUID

from app.repo.episode_repo import EpisodeRepository
from app.models.episode_model import Episode
from app.repo.audit_repo import AuditRepository
from app.services.media_storage_service import MediaStorageService


class EpisodeService:
    """
    Service for episode-related business logic.

    Handles:
    - Episode creation, retrieval, update, deletion
    - Business rules for episode access (free vs premium)
    - Media URL handling (signed URLs for protected content)
    - Audit logging for episode operations
    """

    def __init__(
        self,
        episode_repo: EpisodeRepository,
        audit_repo: AuditRepository,
        media_storage_service: MediaStorageService
    ):
        """
        Initialize episode service.

        Args:
            episode_repo: Episode repository instance
            audit_repo: Audit repository instance
            media_storage_service: Media storage service instance
        """
        self.episode_repo = episode_repo
        self.audit_repo = audit_repo
        self.media_storage_service = media_storage_service

    async def create_episode(self, episode_data: dict) -> Episode:
        """
        Create a new episode.

        Args:
            episode_data: Dictionary containing episode attributes

        Returns:
            Episode: Created episode object
        """
        episode = await self.episode_repo.create(episode_data)

        # Log episode creation
        # await self.audit_repo.log_security_event(
        #     event_type="episode_created",
        #     severity="low",
        #     executing_user=user_id,
        #     details={"episode_id": str(episode.id), "anime_id": str(episode.anime_id)}
        # )

        return episode


    async def get_episodes(
        self,
        skip: int = 0,
        limit: int = 100
    ) -> List[Episode]:
        """Get multiple episodes with pagination."""
        return await self.episode_repo.get_multi(skip=skip, limit=limit)

    async def get_episode(self, episode_id: UUID) -> Optional[Episode]:
        """
        Get episode by ID.

        Args:
            episode_id: Episode ID

        Returns:
            Episode | None: Found episode or None
        """
        return await self.episode_repo.get(episode_id)

    async def get_episode_by_anime_and_number(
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
        return await self.episode_repo.get_by_anime_and_number(anime_id, numero)

    async def get_episodes_by_anime(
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
        return await self.episode_repo.get_by_anime(anime_id, skip=skip, limit=limit)

    async def update_episode(
        self,
        episode_id: UUID,
        episode_data: dict
    ) -> Optional[Episode]:
        """
        Update an existing episode.

        Args:
            episode_id: Episode ID
            episode_data: Dictionary of fields to update

        Returns:
            Episode | None: Updated episode or None if not found
        """
        episode = await self.episode_repo.update(episode_id, episode_data)

        # Log episode update
        # if episode:
        #     await self.audit_repo.log_security_event(
        #         event_type="episode_updated",
        #         severity="low",
        #         executing_user=user_id,
        #         details={"episode_id": str(episode.id), "changes": episode_data}
        #     )

        return episode

    async def delete_episode(self, episode_id: UUID) -> bool:
        """
        Delete an episode.

        Args:
            episode_id: Episode ID

        Returns:
            bool: True if deleted, False if not found
        """
        result = await self.episode_repo.delete(episode_id)

        # Log episode deletion
        # if result:
        #     await self.audit_repo.log_security_event(
        #         event_type="episode_deleted",
        #         severity="medium",
        #         executing_user=user_id,
        #         details={"episode_id": str(episode_id)}
        #     )

        return result

    async def get_watch_url(
        self,
        episode_id: UUID,
        user_id: UUID,
        user_tipo_plano: str
    ) -> dict:
        """
        Get a signed URL for watching an episode.

        Implements business logic for free vs premium content access.

        Args:
            episode_id: Episode ID
            user_id: User ID
            user_tipo_plano: User's subscription plan (free or premium)

        Returns:
            dict: Contains signed_url and expires_in

        Raises:
            PermissionError: If user doesn't have access to the episode
        """
        # Get episode
        episode = await self.episode_repo.get(episode_id)
        if not episode:
            raise ValueError("Episode not found")

        # Check access permissions based on user plan and episode type
        if episode.premium_only and user_tipo_plano != "premium":
            # Log access denied
            # await self.audit_repo.log_security_event(
            #     event_type="premium_content_access_denied",
            #     severity="medium",
            #     executing_user=user_id,
            #     details={
            #         "episode_id": str(episode_id),
            #         "user_id": str(user_id),
            #         "user_plan": user_tipo_plano,
            #         "episode_premium_only": episode.premium_only
            #     }
            # )
            raise PermissionError("Premium subscription required to access this episode")

        # Generate signed URL for media access
        signed_url_data = await self.media_storage_service.generate_signed_url(
            media_url=episode.url_midia_protegida,
            expires_in=300  # 5 minutes
        )

        # Log successful access
        # await self.audit_repo.log_security_event(
        #     event_type="episode_access_granted",
        #     severity="low",
        #     executing_user=user_id,
        #     details={
        #         "episode_id": str(episode_id),
        #         "user_id": str(user_id),
        #         "user_plan": user_tipo_plano
        #     }
        # )

        return signed_url_data

    async def get_free_episodes(
        self,
        skip: int = 0,
        limit: int = 100
    ) -> List[Episode]:
        """
        Get episodes that are free to watch.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List[Episode]: List of free episodes
        """
        return await self.episode_repo.get_free_episodes(skip=skip, limit=limit)

    async def get_premium_episodes(
        self,
        skip: int = 0,
        limit: int = 100
    ) -> List[Episode]:
        """
        Get episodes that require premium subscription.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List[Episode]: List of premium episodes
        """
        return await self.episode_repo.get_premium_only(skip=skip, limit=limit)