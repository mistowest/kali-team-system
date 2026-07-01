"""Expiring signed access tokens and audited source asset retrieval.

This module intentionally uses a signed, short-lived token instead of a static
"secret password" in the URL. The token carries only metadata and is verified
server-side with an HMAC secret that is never sent to the browser.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config.config import get_settings


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64url_decode(value: str) -> bytes:
    pad = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode((value + pad).encode("ascii"))


@dataclass(frozen=True)
class SourceAccessTokenClaims:
    iat: int
    exp: int
    nonce: str
    purpose: str
    subject: str | None = None


class SourceAccessTokenError(ValueError):
    """Raised when a source access token is absent, malformed, expired or invalid."""


class SecureSourceAccessService:
    """Validate source-access tokens and resolve allowlisted frontend source files."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _secret(self) -> bytes:
        return self.settings.SOURCE_ACCESS_TOKEN_SECRET.encode("utf-8")

    def sign(self, *, purpose: str = "source_access", subject: str | None = None, ttl_seconds: int | None = None) -> str:
        now = int(datetime.now(timezone.utc).timestamp())
        ttl = int(ttl_seconds or self.settings.SOURCE_ACCESS_TOKEN_TTL_SECONDS)
        claims = {
            "iat": now,
            "exp": now + ttl,
            "nonce": secrets.token_urlsafe(18),
            "purpose": purpose,
            "subject": subject,
        }
        payload = json.dumps(claims, separators=(",", ":"), sort_keys=True).encode("utf-8")
        encoded = _b64url(payload)
        sig = hmac.new(self._secret(), encoded.encode("ascii"), hashlib.sha256).digest()
        return f"{encoded}.{_b64url(sig)}"

    def verify(self, token: str | None, *, expected_purpose: str = "source_access") -> SourceAccessTokenClaims:
        if not token:
            raise SourceAccessTokenError("missing_token")
        parts = token.split(".")
        if len(parts) != 2 or not all(parts):
            raise SourceAccessTokenError("malformed_token")
        encoded_payload, encoded_sig = parts
        expected_sig = hmac.new(self._secret(), encoded_payload.encode("ascii"), hashlib.sha256).digest()
        try:
            supplied_sig = _b64url_decode(encoded_sig)
            payload = json.loads(_b64url_decode(encoded_payload).decode("utf-8"))
        except Exception as exc:  # pragma: no cover - malformed attacker input
            raise SourceAccessTokenError("malformed_token") from exc
        if not hmac.compare_digest(expected_sig, supplied_sig):
            raise SourceAccessTokenError("invalid_signature")
        now = int(datetime.now(timezone.utc).timestamp())
        try:
            iat = int(payload["iat"])
            exp = int(payload["exp"])
            nonce = str(payload["nonce"])
            purpose = str(payload["purpose"])
        except Exception as exc:
            raise SourceAccessTokenError("invalid_claims") from exc
        if purpose != expected_purpose:
            raise SourceAccessTokenError("invalid_purpose")
        if iat > now + 60:
            raise SourceAccessTokenError("issued_in_future")
        if exp < now:
            raise SourceAccessTokenError("expired_token")
        return SourceAccessTokenClaims(iat=iat, exp=exp, nonce=nonce, purpose=purpose, subject=payload.get("subject"))

    def resolve_allowed_file(self, relative_path: str) -> Path:
        requested = relative_path.strip().lstrip("/")
        if not requested or "\x00" in requested or ".." in Path(requested).parts:
            raise FileNotFoundError("invalid_path")
        base_dir = Path.cwd().resolve()
        allowed_roots = [Path(root).resolve() for root in self.settings.SOURCE_ACCESS_ALLOWED_ROOTS]
        candidate = (base_dir / requested).resolve()
        if not any(candidate == root or root in candidate.parents for root in allowed_roots):
            raise FileNotFoundError("outside_allowed_roots")
        if not candidate.is_file():
            raise FileNotFoundError("missing_file")
        if candidate.stat().st_size > self.settings.SOURCE_ACCESS_MAX_FILE_BYTES:
            raise FileNotFoundError("file_too_large")
        return candidate

    @staticmethod
    def content_type_for(path: Path) -> str:
        suffix = path.suffix.lower()
        return {
            ".js": "application/javascript; charset=utf-8",
            ".mjs": "application/javascript; charset=utf-8",
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".json": "application/json; charset=utf-8",
            ".svg": "image/svg+xml",
        }.get(suffix, "text/plain; charset=utf-8")

    @staticmethod
    def decoy_payload(path: str) -> str:
        suffix = Path(path).suffix.lower()
        if suffix in {".js", ".mjs"}:
            return "/* access denied: decoy bundle */\n(function(){return 'invalid-source-token';})();\n"
        if suffix in {".html", ".htm"}:
            return "<!doctype html><html><head><meta charset='utf-8'><title>Not available</title></head><body></body></html>\n"
        return "not available\n"
