"""Lightweight operational background jobs."""
from __future__ import annotations

import asyncio
import logging
import hashlib
import hmac
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, update

from app.config.config import get_settings
from app.db.session import AsyncSessionLocal
from app.models.email_outbox_model import EmailOutbox
from app.models.comment_model import Comment
from app.models.user_model import User
from app.repo.token_blacklist_repo import TokenBlacklistRepository
from app.services.email_delivery_service import EmailDeliveryService

logger = logging.getLogger(__name__)


def _email_tombstone(email: str) -> str:
    settings = get_settings()
    digest = hmac.new(settings.AUDIT_HASH_SECRET.encode("utf-8"), email.strip().lower().encode("utf-8"), hashlib.sha256).hexdigest()
    return f"purged:{digest}"


async def purge_security_retention_once() -> dict[str, int]:
    """Purge expired security state and minimize retained email outbox metadata."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    grace_cutoff = now - timedelta(hours=max(settings.EXPIRED_TOKEN_PURGE_GRACE_HOURS, 0))
    outbox_cutoff = now - timedelta(days=max(settings.EMAIL_OUTBOX_RETENTION_DAYS, 1))
    deleted_comment_cutoff = now - timedelta(days=max(settings.DELETED_COMMENT_RETENTION_DAYS, 1))

    async with AsyncSessionLocal() as session:
        revoked = await TokenBlacklistRepository(session).purge_expired()
        reset_result = await session.execute(
            update(User)
            .where(User.password_reset_expires_at.is_not(None), User.password_reset_expires_at <= grace_cutoff)
            .values(password_reset_token_hash=None, password_reset_expires_at=None)
        )
        verification_cutoff = now - timedelta(hours=settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS + max(settings.EXPIRED_TOKEN_PURGE_GRACE_HOURS, 0))
        verification_result = await session.execute(
            update(User)
            .where(User.email_verification_sent_at.is_not(None), User.email_verification_sent_at <= verification_cutoff)
            .values(email_verification_token_hash=None, email_verification_sent_at=None)
        )

        expired_plans = await session.execute(
            update(User)
            .where(User.tipo_plano == "premium", User.plan_expires_at.is_not(None), User.plan_expires_at <= now)
            .values(tipo_plano="free", plan_expires_at=None, session_version=User.session_version + 1)
        )

        sent_outbox_minimized = await session.execute(
            update(EmailOutbox)
            .where(
                EmailOutbox.status == "sent",
                ~EmailOutbox.to_email.startswith("email-ref:"),
            )
            .values(
                to_email="email-ref:legacy-minimized",
                subject="[MINIMIZED]",
                body_text="[MINIMIZED]",
                body_html=None,
                last_error=None,
                metadata_json=None,
                purged_at=now,
            )
        )
        expired_outbox = await session.execute(
            delete(EmailOutbox).where(
                EmailOutbox.expires_at.is_not(None),
                EmailOutbox.expires_at <= now,
            )
        )
        stale_outbox = await session.execute(
            update(EmailOutbox)
            .where(
                EmailOutbox.expires_at.is_(None),
                EmailOutbox.created_at <= outbox_cutoff,
                EmailOutbox.purged_at.is_(None),
            )
            .values(
                to_email="purged",
                subject="[PURGED]",
                body_text="[PURGED]",
                body_html=None,
                last_error=None,
                metadata_json=None,
                purged_at=now,
            )
        )
        expired_deleted_comments = await session.execute(
            delete(Comment).where(
                Comment.deleted_at.is_not(None),
                Comment.deleted_at <= deleted_comment_cutoff,
            )
        )
        outbox_delivered = await EmailDeliveryService(session).deliver_pending_once(limit=100)
        await session.commit()
        return {
            "revoked_tokens_deleted": int(revoked or 0),
            "password_reset_tokens_cleared": int(reset_result.rowcount or 0),
            "email_verification_tokens_cleared": int(verification_result.rowcount or 0),
            "expired_premium_plans_downgraded": int(expired_plans.rowcount or 0),
            "email_outbox_deleted": int(expired_outbox.rowcount or 0),
            "email_outbox_minimized": int(stale_outbox.rowcount or 0) + int(sent_outbox_minimized.rowcount or 0),
            "deleted_comments_purged": int(expired_deleted_comments.rowcount or 0),
            "email_outbox_delivered": int(outbox_delivered or 0),
        }


async def token_purge_loop() -> None:
    settings = get_settings()
    while True:
        await asyncio.sleep(max(settings.TOKEN_PURGE_INTERVAL_SECONDS, 60))
        try:
            await purge_security_retention_once()
        except Exception:
            logger.exception("security retention purge failed")
