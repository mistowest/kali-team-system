"""
Episode service handling episode-related business logic.
"""
from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID

from sqlalchemy import select

from sqlalchemy.exc import IntegrityError

from app.repo.episode_repo import EpisodeRepository
from app.models.episode_model import Episode
from app.models.anime_model import Anime
from app.repo.audit_repo import AuditRepository
from app.services.media_storage_service import MediaStorageService
from app.config.config import get_settings
from app.utils.validators import validate_uuid


PRIVILEGED_PLAYBACK_ROLES = {"super_admin", "content_manager"}


class EpisodeService:
    """Episode business logic and media access policy."""

    def __init__(self, episode_repo: EpisodeRepository, audit_repo: AuditRepository, media_storage_service: MediaStorageService):
        self.episode_repo = episode_repo
        self.audit_repo = audit_repo
        self.media_storage_service = media_storage_service

    def _expected_media_prefix(self, anime_id: UUID, numero: int) -> str:
        return f"episodes/{anime_id}/{numero}/"

    def _validate_episode_media_scope(self, episode_data: dict, *, anime_id: UUID, numero: int) -> None:
        media_ref = episode_data.get("url_midia_protegida")
        if not media_ref:
            return
        expected = self._expected_media_prefix(anime_id, numero)
        if not str(media_ref).startswith(expected):
            raise ValueError("Episode media must be stored under episodes/<anime_id>/<episode_number>/")

    @staticmethod
    def _plan_is_active(user_tipo_plano: str, plan_expires_at: datetime | None = None) -> bool:
        if user_tipo_plano != "premium":
            return False
        if plan_expires_at is not None:
            if plan_expires_at.tzinfo is None:
                plan_expires_at = plan_expires_at.replace(tzinfo=timezone.utc)
            if plan_expires_at <= datetime.now(timezone.utc):
                return False
        return True

    async def create_episode(self, episode_data: dict, actor_id: UUID | None = None, client_addr: str | None = None) -> Episode:
        anime_result = await self.episode_repo.session.execute(select(Anime.id).where(Anime.id == episode_data["anime_id"]))
        if anime_result.scalar_one_or_none() is None:
            raise ValueError("Anime does not exist")
        self._validate_episode_media_scope(episode_data, anime_id=episode_data["anime_id"], numero=episode_data["numero"])
        existing = await self.episode_repo.get_by_anime_and_number(episode_data["anime_id"], episode_data["numero"])
        if existing:
            raise ValueError("Episode number already exists for anime")
        try:
            async with self.episode_repo.session.begin_nested():
                episode = await self.episode_repo.create(episode_data)
        except IntegrityError as exc:
            raise ValueError("Episode number already exists for anime") from exc
        await self.audit_repo.log_security_event(
            event_type="episode_created",
            severity="low",
            table_name="episodes",
            operation="INSERT",
            executing_user=actor_id,
            client_addr=client_addr or "unknown",
            details={"episode_id": str(episode.id), "anime_id": str(episode.anime_id)},
        )
        return episode

    async def get_episodes(self, skip: int = 0, limit: int = 100) -> List[Episode]:
        return await self.episode_repo.get_public_episodes(skip=skip, limit=limit)

    async def get_episode(self, episode_id: UUID) -> Optional[Episode]:
        return await self.episode_repo.get_available(episode_id)

    async def get_episode_admin(self, episode_id: UUID) -> Optional[Episode]:
        return await self.episode_repo.get(episode_id)

    async def get_episode_by_anime_and_number(self, anime_id: UUID, numero: int) -> Optional[Episode]:
        return await self.episode_repo.get_by_anime_and_number(anime_id, numero)

    async def get_episodes_by_anime(self, anime_id: UUID, skip: int = 0, limit: int = 100) -> List[Episode]:
        return await self.episode_repo.get_by_anime(anime_id, skip=skip, limit=limit, available_only=True)

    async def update_episode(self, episode_id: UUID, episode_data: dict, actor_id: UUID | None = None, client_addr: str | None = None) -> Optional[Episode]:
        current = await self.episode_repo.get(episode_id)
        if not current:
            return None
        target_numero = episode_data.get("numero", current.numero)
        if "numero" in episode_data:
            existing = await self.episode_repo.get_by_anime_and_number(current.anime_id, episode_data["numero"])
            if existing and existing.id != episode_id:
                raise ValueError("Episode number already exists for anime")
        final_media_ref = episode_data.get("url_midia_protegida", current.url_midia_protegida)
        self._validate_episode_media_scope({"url_midia_protegida": final_media_ref}, anime_id=current.anime_id, numero=target_numero)
        try:
            async with self.episode_repo.session.begin_nested():
                episode = await self.episode_repo.update(episode_id, episode_data)
        except IntegrityError as exc:
            raise ValueError("Episode number already exists for anime") from exc
        if episode:
            await self.audit_repo.log_security_event(
                event_type="episode_updated",
                severity="low",
                table_name="episodes",
                operation="UPDATE",
                executing_user=actor_id,
                client_addr=client_addr or "unknown",
                details={"episode_id": str(episode.id), "changed_fields": sorted(episode_data.keys())},
            )
        return episode

    async def delete_episode(self, episode_id: UUID, actor_id: UUID | None = None, client_addr: str | None = None) -> bool:
        result = await self.episode_repo.delete(episode_id)
        if result:
            await self.audit_repo.log_security_event(
                event_type="episode_deleted",
                severity="medium",
                table_name="episodes",
                operation="DELETE",
                executing_user=actor_id,
                client_addr=client_addr or "unknown",
                details={"episode_id": str(episode_id)},
            )
        return result

    async def can_watch_episode(self, episode: Episode, user_tipo_plano: str, user_role: str | None, plan_expires_at: datetime | None = None) -> bool:
        anime = getattr(episode, "anime", None)
        if anime is not None and anime.status_disponibilidade != "available" and user_role not in PRIVILEGED_PLAYBACK_ROLES:
            return False
        return not episode.premium_only or self._plan_is_active(user_tipo_plano, plan_expires_at) or user_role in PRIVILEGED_PLAYBACK_ROLES

    async def get_watch_url(self, episode_id: UUID, user_id: UUID, user_tipo_plano: str, user_role: str | None = None, client_addr: str | None = None, plan_expires_at: datetime | None = None) -> dict:
        episode = await self.episode_repo.get(episode_id)
        if not episode:
            raise ValueError("Episode not found")
        if not await self.can_watch_episode(episode, user_tipo_plano, user_role, plan_expires_at):
            await self.audit_repo.log_security_event(
                event_type="episode_access_denied",
                severity="medium",
                table_name="episodes",
                operation="READ",
                executing_user=user_id,
                client_addr=client_addr or "unknown",
                details={
                    "episode_id": str(episode_id),
                    "user_plan": user_tipo_plano,
                    "episode_premium_only": episode.premium_only,
                    "anime_status": getattr(getattr(episode, "anime", None), "status_disponibilidade", None),
                },
            )
            raise PermissionError("Episode is not available for this user")
        await self.audit_repo.log_security_event(
            event_type="episode_watch_bootstrap_granted",
            severity="low",
            table_name="episodes",
            operation="READ",
            executing_user=user_id,
            client_addr=client_addr or "unknown",
            details={"episode_id": str(episode_id), "user_plan": user_tipo_plano},
        )
        settings = get_settings()
        return {"stream_url": f"{settings.MEDIA_BASE_URL}/episodes/{validate_uuid(episode_id)}/content", "expires_in": settings.MEDIA_URL_EXPIRES_IN}

    async def get_free_episodes(self, skip: int = 0, limit: int = 100) -> List[Episode]:
        return await self.episode_repo.get_free_episodes(skip=skip, limit=limit)

    async def get_premium_episodes(self, skip: int = 0, limit: int = 100) -> List[Episode]:
        return await self.episode_repo.get_premium_only(skip=skip, limit=limit)
