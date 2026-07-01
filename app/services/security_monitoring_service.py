"""Security monitoring, deterministic interpretation, SIEM export and Discord webhook notifications."""
from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib import request as urllib_request
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.config import get_settings
from app.models.security_ip_block_model import SecurityIPBlock, SecuritySignal
from app.repo.audit_repo import AuditRepository

logger = logging.getLogger("calangotube.security")

SEVERITY_SCORE = {"informational": 5, "info": 5, "low": 20, "medium": 50, "high": 80, "critical": 100}
SEVERITY_ORDER = {"informational": 0, "info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SecurityMonitoringService:
    """Central place for SIEM-ready security events and automated containment."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.settings = get_settings()
        self.audit = AuditRepository(session)

    def _score_event(self, event_type: str, severity: str, details: dict[str, Any] | None = None) -> int:
        details = details or {}
        base = SEVERITY_SCORE.get(severity.lower(), 20)
        if event_type.startswith("honeypot_fake_admin_login_success"):
            return 100
        if event_type.startswith("honeypot"):
            return 100
        if event_type in {"bait_anime_access_attempt", "bait_login_field_tampering", "bait_registration_field_tampering"}:
            return 98
        if event_type.startswith("bait_"):
            return 95
        if details.get("source") == "hidden_form_bait":
            return max(base, 90)
        if event_type in {"admin_strong_mfa_locked", "admin_mfa_challenge_locked"}:
            return max(base, 85)
        return base

    def _interpret(self, event_type: str, severity: str, score: int, details: dict[str, Any] | None = None) -> str:
        details = details or {}
        if event_type.startswith("honeypot_fake_admin_login_success"):
            return "Fake administrative console accepted bait credentials admin:admin. This is a deliberate low-interaction honeypot; treat as high-confidence intrusion or automated exploitation."
        if event_type.startswith("honeypot_fake_admin"):
            return "Fake administrative panel was touched. Legitimate operators use the hidden, authenticated operator flow; treat this as reconnaissance against administrative surfaces."
        if event_type == "honeypot_client_tamper_signal":
            return "Client-side honeypot guard detected inspection/tampering behavior inside a bait page. Browser anti-debugging is best-effort, but the signal is useful for correlation."
        if event_type.startswith("honeypot"):
            return "Interaction with a non-public honeypot route. Legitimate clients should not know or call this endpoint. Treat as reconnaissance or automated probing."
        if event_type == "bait_anime_access_attempt":
            return "Client requested a deliberately unlisted and unavailable bait anime. This mirrors anti-cheat bait-item logic: legitimate catalogue flows never expose this identifier."
        if event_type.startswith("bait_price"):
            return "Client supplied or manipulated a forbidden client-side price/bait field. Backend pricing must be authoritative; this is treated as tampering."
        if event_type.startswith("bait_item"):
            return "Client attempted to claim a bait item unavailable through legitimate UI flow, similar to game anti-cheat bait items."
        if "mfa" in event_type and score >= 80:
            return "Administrative MFA/step-up abuse signal. Review the session and account before allowing privileged actions."
        if score >= 80:
            return "High-confidence security signal. Automatic temporary containment may be appropriate."
        return "Security event recorded for correlation and SIEM analysis."

    async def _write_jsonl(self, payload: dict[str, Any]) -> None:
        if not self.settings.SECURITY_SIEM_JSON_LOG_ENABLED:
            return
        path = Path(self.settings.SECURITY_SIEM_JSON_LOG_PATH)
        path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(payload, default=str, ensure_ascii=False, separators=(",", ":")) + "\n"
        await asyncio.to_thread(lambda: path.open("a", encoding="utf-8").write(line))

    async def _send_discord(self, payload: dict[str, Any]) -> None:
        if not self.settings.SECURITY_WEBHOOK_ENABLED or not self.settings.DISCORD_WEBHOOK_URL:
            return
        min_level = SEVERITY_ORDER.get(self.settings.SECURITY_WEBHOOK_MIN_SEVERITY.lower(), 3)
        if SEVERITY_ORDER.get(str(payload.get("severity", "low")).lower(), 1) < min_level:
            return
        content = {
            "username": "CalangoTube SIEM",
            "embeds": [
                {
                    "title": f"{payload.get('severity','high').upper()} · {payload.get('event_type')}",
                    "description": payload.get("interpretation", "Security event"),
                    "fields": [
                        {"name": "IP", "value": str(payload.get("client_addr") or "unknown"), "inline": True},
                        {"name": "Action", "value": str(payload.get("action_taken") or "logged"), "inline": True},
                        {"name": "Score", "value": str(payload.get("score") or 0), "inline": True},
                    ],
                }
            ],
        }
        data = json.dumps(content).encode("utf-8")
        req = urllib_request.Request(
            self.settings.DISCORD_WEBHOOK_URL,
            data=data,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "CalangoTube-SIEM/1.0 (+local-lab)",
            },
            method="POST",
        )
        def _post() -> None:
            with urllib_request.urlopen(req, timeout=5) as resp:
                resp.read()
        try:
            await asyncio.to_thread(_post)
        except Exception:
            logger.exception("discord security webhook delivery failed")

    async def is_ip_blocked(self, client_addr: str) -> SecurityIPBlock | None:
        now = _utcnow()
        result = await self.session.execute(
            select(SecurityIPBlock)
            .where(SecurityIPBlock.client_addr == client_addr, SecurityIPBlock.active.is_(True))
            .order_by(SecurityIPBlock.created_at.desc())
            .limit(1)
        )
        block = result.scalar_one_or_none()
        if not block:
            return None
        if not block.permanent and block.blocked_until is not None:
            blocked_until = block.blocked_until
            if blocked_until.tzinfo is None:
                blocked_until = blocked_until.replace(tzinfo=timezone.utc)
            if blocked_until <= now:
                block.active = False
                block.unblocked_at = now
                block.reason = f"expired:{block.reason}"
                await self.session.flush()
                return None
        return block

    async def block_ip(self, *, client_addr: str, reason: str, source_event: str, severity: str = "high", ttl_seconds: int | None = None, permanent: bool = False, executing_user: UUID | None = None, details: dict[str, Any] | None = None) -> SecurityIPBlock:
        now = _utcnow()
        block = SecurityIPBlock(
            client_addr=client_addr,
            reason=reason[:200],
            source_event=source_event,
            severity=severity,
            permanent=permanent,
            blocked_until=None if permanent else now + timedelta(seconds=ttl_seconds or self.settings.SECURITY_AUTO_BLOCK_TTL_SECONDS),
            executing_user=executing_user,
            details=details or {},
        )
        self.session.add(block)
        await self.audit.log_security_event(event_type="security_ip_blocked", severity=severity, executing_user=executing_user, client_addr=client_addr, details={"reason": reason, "source_event": source_event, "permanent": permanent})
        await self.session.flush()
        return block

    async def unblock_ip(self, block_id: UUID, *, actor_id: UUID, reason: str) -> bool:
        result = await self.session.execute(select(SecurityIPBlock).where(SecurityIPBlock.id == block_id).with_for_update())
        block = result.scalar_one_or_none()
        if not block or not block.active:
            return False
        block.active = False
        block.unblocked_by = actor_id
        block.unblocked_at = _utcnow()
        block.reason = f"unblocked:{reason[:180]}"
        await self.audit.log_security_event(event_type="security_ip_unblocked", severity="high", executing_user=actor_id, client_addr=block.client_addr, details={"block_id": str(block.id), "reason": reason})
        await self.session.flush()
        return True

    async def record_signal(self, *, event_type: str, severity: str, client_addr: str | None, executing_user: UUID | None = None, details: dict[str, Any] | None = None, auto_block: bool | None = None, block_ttl_seconds: int | None = None, permanent_block: bool = False) -> SecuritySignal:
        details = details or {}
        score = self._score_event(event_type, severity, details)
        interpretation = self._interpret(event_type, severity, score, details)
        action_taken = "logged"
        if auto_block is None:
            auto_block = self.settings.SECURITY_AUTO_BLOCK_ENABLED and score >= self.settings.SECURITY_AUTO_BLOCK_MIN_SCORE
        if auto_block and client_addr and client_addr != "unknown":
            await self.block_ip(client_addr=client_addr, reason=interpretation, source_event=event_type, severity=severity, ttl_seconds=block_ttl_seconds, permanent=permanent_block, executing_user=executing_user, details=details)
            action_taken = "ip_blocked_permanent" if permanent_block else "ip_blocked_temporary"
        signal = SecuritySignal(event_type=event_type, severity=severity, client_addr=client_addr, executing_user=executing_user, interpretation=interpretation, action_taken=action_taken, score=score, details=details)
        self.session.add(signal)
        await self.audit.log_security_event(event_type=event_type, severity=severity, executing_user=executing_user, client_addr=client_addr, details={**details, "siem_score": score, "interpretation": interpretation, "action_taken": action_taken})
        await self.session.flush()
        payload = {"app": self.settings.SECURITY_WAZUH_APP_NAME, "type": event_type, "timestamp": _utcnow().isoformat(), "event_type": event_type, "severity": severity, "client_addr": client_addr, "src_ip": client_addr, "executing_user": str(executing_user) if executing_user else None, "score": score, "interpretation": interpretation, "action_taken": action_taken, "details": details}
        await self._write_jsonl(payload)
        await self._send_discord(payload)
        return signal
