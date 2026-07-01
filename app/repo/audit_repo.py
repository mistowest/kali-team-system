"""
Audit repository for security event logging.
"""
from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import insert, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.config import get_settings
from app.models.audit_model import SecurityEventLog, UserChangesLog

SENSITIVE_DETAIL_KEYS = {
    "token", "access_token", "refresh_token", "password", "senha", "secret", "key", "api_key",
    "authorization", "cookie", "csrf", "signature", "entitlement_reference", "reset_token",
    "verification_token", "external_id", "email", "query_text", "url_midia_protegida",
    "texto", "text", "body", "content", "comment_text", "deleted_comment_text",
    "reason", "moderation_reason", "delete_reason", "rejection_reason",
}


class AuditRepository:
    """Repository for tamper-evident audit logging operations.

    The HMAC chain is protected with transaction-scoped advisory locks so two
    concurrent events cannot read the same tail and fork the chain.
    """

    def __init__(self, session: AsyncSession):
        self.session = session
        self.settings = get_settings()

    def _sanitize_details(self, value: Any) -> Any:
        if isinstance(value, dict):
            safe = {}
            for key, item in value.items():
                key_s = str(key)
                key_l = key_s.lower()
                safe[key_s] = "[REDACTED]" if any(marker in key_l for marker in SENSITIVE_DETAIL_KEYS) else self._sanitize_details(item)
            return safe
        if isinstance(value, list):
            return [self._sanitize_details(item) for item in value[:50]]
        if isinstance(value, str) and len(value) > 300:
            return value[:300] + "...[TRUNCATED]"
        return value

    def _hash_payload(self, model_name: str, values: dict, previous_hash: str | None) -> str:
        payload = {
            "model": model_name,
            "previous_hash": previous_hash,
            "values": {key: str(value) if isinstance(value, UUID) else value for key, value in values.items()},
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
        return hmac.new(self.settings.AUDIT_HASH_SECRET.encode("utf-8"), canonical, hashlib.sha256).hexdigest()

    async def _lock_chain(self, chain_name: str) -> None:
        # Stable lock id derived from SHA256 prefix, scoped to current transaction.
        digest = hashlib.sha256(chain_name.encode("utf-8")).digest()
        lock_id = int.from_bytes(digest[:8], "big", signed=False) % (2**63 - 1)
        await self.session.execute(text("SELECT pg_advisory_xact_lock(:lock_id)").bindparams(lock_id=lock_id))

    async def _last_security_hash(self) -> str | None:
        result = await self.session.execute(select(SecurityEventLog.event_hash).order_by(SecurityEventLog.created_at.desc(), SecurityEventLog.id.desc()).limit(1))
        return result.scalar_one_or_none()

    async def _last_user_change_hash(self) -> str | None:
        result = await self.session.execute(select(UserChangesLog.event_hash).order_by(UserChangesLog.created_at.desc(), UserChangesLog.id.desc()).limit(1))
        return result.scalar_one_or_none()

    async def log_security_event(
        self,
        event_type: str,
        severity: str,
        table_name: Optional[str] = None,
        operation: Optional[str] = None,
        executing_user: Optional[UUID] = None,
        query_text: Optional[str] = None,
        client_addr: Optional[str] = None,
        details: Optional[dict] = None,
    ) -> SecurityEventLog | None:
        safe_details = self._sanitize_details(details or {})
        values = {
            "event_type": event_type,
            "severity": severity,
            "table_name": table_name,
            "operation": operation,
            "executing_user": executing_user,
            "query_text": None,
            "client_addr": client_addr,
            "details": safe_details,
        }
        try:
            await self._lock_chain("app_audit.security_event_log")
            previous_hash = await self._last_security_hash()
            values["previous_hash"] = previous_hash
            values["event_hash"] = self._hash_payload("security_event_log", values, previous_hash)
            async with self.session.begin_nested():
                stmt = insert(SecurityEventLog).values(**values).returning(SecurityEventLog.id)
                result = await self.session.execute(stmt)
                await self.session.flush()
                return await self.session.get(SecurityEventLog, result.scalar_one())
        except Exception:
            severity_l = severity.lower()
            if severity_l in {"high", "critical"} and self.settings.AUDIT_FAIL_CLOSED_FOR_HIGH_SEVERITY:
                raise
            if severity_l == "medium" and (self.settings.AUDIT_FAIL_CLOSED_FOR_MEDIUM_SEVERITY or self.settings.is_production_like):
                raise
            return None


    async def log_security_event_durable(
        self,
        event_type: str,
        severity: str,
        table_name: Optional[str] = None,
        operation: Optional[str] = None,
        executing_user: Optional[UUID] = None,
        query_text: Optional[str] = None,
        client_addr: Optional[str] = None,
        details: Optional[dict] = None,
    ) -> SecurityEventLog | None:
        """Write a security event in its own transaction.

        Use this for denied actions and auth failures that must survive rollback
        of the business request.
        """
        from app.db.session import AsyncSessionLocal

        async with AsyncSessionLocal() as session:
            repo = AuditRepository(session)
            event = await repo.log_security_event(
                event_type=event_type,
                severity=severity,
                table_name=table_name,
                operation=operation,
                executing_user=executing_user,
                query_text=query_text,
                client_addr=client_addr,
                details=details,
            )
            await session.commit()
            return event

    async def log_user_change(
        self,
        table_name: str,
        operation: str,
        executing_user: Optional[UUID] = None,
        old_row: Optional[dict] = None,
        new_row: Optional[dict] = None,
    ) -> UserChangesLog | None:
        values = {
            "table_name": table_name,
            "operation": operation,
            "executing_user": executing_user,
            "old_row": self._sanitize_details(old_row or {}),
            "new_row": self._sanitize_details(new_row or {}),
        }
        try:
            await self._lock_chain("app_audit.user_changes_log")
            previous_hash = await self._last_user_change_hash()
            values["previous_hash"] = previous_hash
            values["event_hash"] = self._hash_payload("user_changes_log", values, previous_hash)
            async with self.session.begin_nested():
                stmt = insert(UserChangesLog).values(**values).returning(UserChangesLog.id)
                result = await self.session.execute(stmt)
                await self.session.flush()
                return await self.session.get(UserChangesLog, result.scalar_one())
        except Exception:
            if self.settings.AUDIT_FAIL_CLOSED_FOR_HIGH_SEVERITY:
                raise
            return None
