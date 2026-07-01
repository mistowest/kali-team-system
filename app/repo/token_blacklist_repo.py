"""Repository for persistent token revocation."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.revoked_token_model import RevokedToken


class TokenBlacklistRepository:
    """Persist and query revoked JWT IDs without owning request transaction boundaries."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def is_revoked(self, jti: str) -> bool:
        return await self.get_active_revocation(jti) is not None

    async def get_active_revocation(self, jti: str) -> RevokedToken | None:
        result = await self.session.execute(
            select(RevokedToken).where(
                RevokedToken.jti == jti,
                RevokedToken.expires_at > datetime.now(timezone.utc),
            )
        )
        return result.scalar_one_or_none()

    async def revoke(self, *, jti: str, exp: int | None, token_type: str, subject: Optional[str] = None) -> bool:
        """Revoke a token JTI using a savepoint, not a request-level commit.

        Returns True when this call inserted the revocation, False when the JTI
        was already revoked or already expired. Refresh rotation must treat False
        as replay.
        """
        expires_at = datetime.fromtimestamp(exp, tz=timezone.utc) if exp else datetime.now(timezone.utc)
        if expires_at <= datetime.now(timezone.utc):
            return False
        try:
            async with self.session.begin_nested():
                self.session.add(RevokedToken(jti=jti, token_type=token_type, subject=subject, expires_at=expires_at))
                await self.session.flush()
            return True
        except IntegrityError:
            return False

    async def purge_expired(self) -> int:
        result = await self.session.execute(delete(RevokedToken).where(RevokedToken.expires_at <= datetime.now(timezone.utc)))
        await self.session.flush()
        return int(result.rowcount or 0)
