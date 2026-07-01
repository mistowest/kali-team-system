"""
Comment service handling comment-related business logic.
"""
from datetime import datetime, timezone
import hashlib
import hmac
from typing import List, Optional
import time
from uuid import UUID

from app.repo.comment_repo import CommentRepository
from app.repo.episode_repo import EpisodeRepository
from app.models.comment_model import Comment
from app.models.comment_moderation_event_model import CommentModerationEvent
from app.models.user_model import User
from app.repo.audit_repo import AuditRepository
from app.security.dependencies import get_user_role_name
from app.services.episode_service import EpisodeService
from app.services.media_storage_service import MediaStorageService
from app.utils.validators import normalize_plain_text
from app.config.config import get_settings
from app.services.redis_client import get_redis_client


MODERATION_DELETE_ROLES = {"moderator", "super_admin"}
_MEMORY_COMMENT_BUCKETS: dict[str, list[float]] = {}


class CommentRateLimitExceeded(ValueError):
    """Raised when a user exceeds comment creation limits."""



class CommentService:
    """Comment creation, retrieval, update, deletion and moderation."""

    def __init__(self, comment_repo: CommentRepository, audit_repo: AuditRepository):
        self.comment_repo = comment_repo
        self.audit_repo = audit_repo


    async def _check_comment_rate_limit(self, actor_id: UUID | None, episodio_id: UUID, client_addr: str | None) -> None:
        settings = get_settings()
        actor_key = str(actor_id) if actor_id else "anonymous"
        key = f"comment-create:{actor_key}:{episodio_id}:{client_addr or 'unknown'}"
        redis = get_redis_client()
        if redis is not None:
            try:
                count = await redis.incr(key)
                if count == 1:
                    await redis.expire(key, 60)
                if int(count) > settings.COMMENT_CREATE_RATE_LIMIT_PER_MINUTE:
                    raise CommentRateLimitExceeded("Too many comments")
                return
            except CommentRateLimitExceeded:
                raise
            except Exception as exc:
                if settings.REQUIRE_REDIS_RATE_LIMIT or settings.is_production_like:
                    raise CommentRateLimitExceeded("Comment rate limit backend unavailable") from exc
        now = time.time()
        bucket = [ts for ts in _MEMORY_COMMENT_BUCKETS.get(key, []) if now - ts < 60]
        if len(bucket) >= settings.COMMENT_CREATE_RATE_LIMIT_PER_MINUTE:
            _MEMORY_COMMENT_BUCKETS[key] = bucket
            raise CommentRateLimitExceeded("Too many comments")
        bucket.append(now)
        _MEMORY_COMMENT_BUCKETS[key] = bucket

    async def _can_user_comment_on_episode(self, episodio_id: UUID, user_tipo_plano: str, user_role: str | None, plan_expires_at: datetime | None = None) -> bool:
        episode_repo = EpisodeRepository(self.comment_repo.session)
        episode_service = EpisodeService(episode_repo=episode_repo, audit_repo=self.audit_repo, media_storage_service=MediaStorageService())
        episode = await episode_repo.get(episodio_id)
        if not episode:
            raise ValueError("Episode not found")
        return await episode_service.can_watch_episode(episode, user_tipo_plano, user_role, plan_expires_at)

    async def create_comment(
        self,
        comment_data: dict,
        actor_id: UUID | None = None,
        user_tipo_plano: str = "free",
        user_role: str | None = None,
        plan_expires_at: datetime | None = None,
        client_addr: str | None = None,
    ) -> Comment:
        episodio_id = comment_data.get("episodio_id")
        if not isinstance(episodio_id, UUID):
            raise ValueError("Invalid episode")
        await self._check_comment_rate_limit(actor_id, episodio_id, client_addr)
        if not await self._can_user_comment_on_episode(episodio_id, user_tipo_plano, user_role, plan_expires_at):
            await self.audit_repo.log_security_event_durable(
                event_type="comment_creation_denied",
                severity="medium",
                table_name="comments",
                operation="INSERT",
                executing_user=actor_id,
                client_addr=client_addr or "unknown",
                details={"episode_id": str(episodio_id), "reason": "episode_not_available_for_user"},
            )
            raise PermissionError("Cannot comment on this episode")
        if "texto" in comment_data:
            comment_data["texto"] = normalize_plain_text(comment_data["texto"])
        comment_data.setdefault("moderation_status", "pending")
        comment = await self.comment_repo.create(comment_data)
        await self.audit_repo.log_security_event(
            event_type="comment_created",
            severity="low",
            table_name="comments",
            operation="INSERT",
            executing_user=actor_id,
            client_addr=client_addr or "unknown",
            details={"comment_id": str(comment.id), "episode_id": str(comment.episodio_id), "status": comment.moderation_status},
        )
        return comment

    async def get_comment(self, comment_id: UUID) -> Optional[Comment]:
        return await self.comment_repo.get(comment_id)

    async def get_comments_by_episode(
        self,
        episodio_id: UUID,
        skip: int = 0,
        limit: int = 100,
        approved_only: bool = True,
        user_tipo_plano: str = "free",
        user_role: str | None = None,
        plan_expires_at: datetime | None = None,
        require_watch_access: bool = False,
    ) -> List[Comment]:
        episode_repo = EpisodeRepository(self.comment_repo.session)
        if approved_only:
            episode = await episode_repo.get_available(episodio_id)
            if episode is None:
                raise ValueError("Episode not found")
            if (require_watch_access or getattr(episode, "premium_only", False)) and not await self._can_user_comment_on_episode(
                episodio_id,
                user_tipo_plano,
                user_role,
                plan_expires_at,
            ):
                raise PermissionError("Cannot read comments for this episode")
            return await self.comment_repo.get_approved_comments(episodio_id, skip=skip, limit=limit)
        return await self.comment_repo.get_by_episode(episodio_id, skip=skip, limit=limit)

    async def get_comments_by_user(self, usuario_id: UUID, skip: int = 0, limit: int = 100) -> List[Comment]:
        return await self.comment_repo.get_by_user(usuario_id, skip=skip, limit=limit)

    async def update_comment_text_as_user(self, comment_id: UUID, comment_data: dict, actor: User, client_addr: str | None = None) -> Optional[Comment]:
        existing = await self.comment_repo.get_for_update(comment_id)
        if not existing:
            return None
        if existing.usuario_id != actor.id:
            await self.audit_repo.log_security_event_durable(
                event_type="comment_update_denied",
                severity="medium",
                table_name="comments",
                operation="UPDATE",
                executing_user=actor.id,
                client_addr=client_addr or "unknown",
                details={"comment_id": str(comment_id), "reason": "not_owner"},
            )
            raise PermissionError("Cannot modify this comment")
        return await self.update_comment(comment_id, comment_data, actor_id=actor.id, client_addr=client_addr)

    async def delete_comment_as_user(self, comment_id: UUID, actor: User, client_addr: str | None = None) -> bool:
        existing = await self.comment_repo.get(comment_id)
        if not existing:
            return False
        role = get_user_role_name(actor)
        if existing.usuario_id != actor.id and role not in MODERATION_DELETE_ROLES:
            await self.audit_repo.log_security_event_durable(
                event_type="comment_delete_denied",
                severity="medium",
                table_name="comments",
                operation="DELETE",
                executing_user=actor.id,
                client_addr=client_addr or "unknown",
                details={"comment_id": str(comment_id), "reason": "not_owner_or_moderator"},
            )
            raise PermissionError("Cannot delete this comment")
        return await self.delete_comment(comment_id, actor_id=actor.id, client_addr=client_addr)

    async def update_comment(self, comment_id: UUID, comment_data: dict, actor_id: UUID | None = None, client_addr: str | None = None) -> Optional[Comment]:
        if "texto" in comment_data:
            existing = await self.comment_repo.get_for_update(comment_id)
            if not existing or getattr(existing, "deleted_at", None) is not None:
                return None
            comment_data["texto"] = normalize_plain_text(comment_data["texto"])
            comment_data["moderation_status"] = "pending"
            comment_data["aprovado_em"] = None
            comment_data["moderado_por"] = None
            comment_data["moderation_reason"] = None
            comment_data["moderation_version"] = int(existing.moderation_version or 0) + 1
        comment = await self.comment_repo.update(comment_id, comment_data)
        if comment:
            await self.audit_repo.log_security_event(
                event_type="comment_updated",
                severity="low",
                table_name="comments",
                operation="UPDATE",
                executing_user=actor_id,
                client_addr=client_addr or "unknown",
                details={"comment_id": str(comment_id), "changed_fields": sorted(comment_data.keys())},
            )
        return comment

    async def delete_comment(self, comment_id: UUID, actor_id: UUID | None = None, client_addr: str | None = None) -> bool:
        existing = await self.comment_repo.get_for_update(comment_id)
        if not existing or getattr(existing, "deleted_at", None) is not None:
            return False
        settings = get_settings()
        text_hash = hmac.new(
            settings.AUDIT_HASH_SECRET.encode("utf-8"),
            (existing.texto or "").encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        user_ref = hmac.new(
            settings.AUDIT_HASH_SECRET.encode("utf-8"),
            str(existing.usuario_id).encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        reason_hash = None
        if existing.moderation_reason:
            reason_hash = hmac.new(
                settings.AUDIT_HASH_SECRET.encode("utf-8"),
                existing.moderation_reason.encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
        moderator_ref = None
        if existing.moderado_por:
            moderator_ref = hmac.new(
                settings.AUDIT_HASH_SECRET.encode("utf-8"),
                str(existing.moderado_por).encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
        snapshot = {
            "comment_id": str(existing.id),
            "episode_id": str(existing.episodio_id),
            "user_ref": user_ref,
            "text_hash": text_hash,
            "text_len": len(existing.texto or ""),
            "moderation_status": existing.moderation_status,
            "approved_at": existing.aprovado_em.isoformat() if existing.aprovado_em else None,
            "moderator_ref": moderator_ref,
            "moderation_reason_hash": reason_hash,
            "moderation_reason_len": len(existing.moderation_reason or ""),
            "moderation_version": int(existing.moderation_version or 0),
            "created_at": existing.created_at.isoformat() if existing.created_at else None,
            "updated_at": existing.updated_at.isoformat() if existing.updated_at else None,
        }
        result = await self.comment_repo.soft_delete(
            comment_id,
            {
                "texto": "[DELETED]",
                "deleted_at": datetime.now(timezone.utc),
                "deleted_by": actor_id,
                "delete_reason": "Deleted by user or moderator",
                "deleted_text_hash": text_hash,
                "moderation_status": "rejected",
                "moderation_reason": "Deleted",
                "moderation_version": int(existing.moderation_version or 0) + 1,
            },
        )
        if result:
            await self.audit_repo.log_security_event(
                event_type="comment_deleted",
                severity="medium",
                table_name="comments",
                operation="DELETE",
                executing_user=actor_id,
                client_addr=client_addr or "unknown",
                details={"comment_id": str(comment_id), "deleted_comment_snapshot": snapshot},
            )
        return result

    async def moderate_comment(self, comment_id: UUID, aprovado: bool, moderado_por: UUID, reason: str | None = None, client_addr: str | None = None) -> Optional[Comment]:
        existing = await self.comment_repo.get_for_update(comment_id)
        if not existing or getattr(existing, "deleted_at", None) is not None:
            return None
        if not aprovado and not normalize_plain_text(reason or ""):
            raise ValueError("Rejected comments require a moderation reason")
        status = "approved" if aprovado else "rejected"
        previous_status = existing.moderation_status
        version = int(existing.moderation_version or 0) + 1
        comment_data = {
            "moderation_status": status,
            "aprovado_em": datetime.now(timezone.utc) if aprovado else None,
            "moderado_por": moderado_por,
            "moderation_reason": normalize_plain_text(reason or ""),
            "moderation_version": version,
        }
        comment = await self.comment_repo.update(comment_id, comment_data)
        self.comment_repo.session.add(CommentModerationEvent(
            comment_id=comment_id,
            moderator_id=moderado_por,
            approved=aprovado,
            status=status,
            reason=normalize_plain_text(reason or ""),
            previous_status=previous_status,
            moderation_version=version,
        ))
        await self.comment_repo.session.flush()
        if comment:
            await self.audit_repo.log_security_event(
                event_type="comment_approved" if aprovado else "comment_rejected",
                severity="low",
                table_name="comments",
                operation="UPDATE",
                executing_user=moderado_por,
                client_addr=client_addr or "unknown",
                details={"comment_id": str(comment_id), "moderated_by": str(moderado_por), "status": status, "previous_status": previous_status, "moderation_version": version},
            )
        return comment
