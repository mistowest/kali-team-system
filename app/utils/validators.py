"""
Reusable input validators and safe text helpers.
"""
from __future__ import annotations

import re
import uuid
from urllib.parse import urlparse

from app.config.config import get_settings

VALID_PLANS = {"free", "premium"}
VALID_ANIME_STATUSES = {"available", "coming_soon", "unavailable"}
VALID_ROLES = {"super_admin", "content_manager", "moderator", "premium_user", "free_user"}


def validate_email_format(email: str) -> str:
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if not re.match(pattern, email):
        raise ValueError("Invalid email format")
    return email.strip().lower()


def validate_password_strength(password: str) -> str:
    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters long")
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Password must not exceed 72 UTF-8 bytes")
    checks = [
        re.search(r"[A-Z]", password),
        re.search(r"[a-z]", password),
        re.search(r"\d", password),
        re.search(r"[^A-Za-z0-9]", password),
    ]
    if sum(bool(check) for check in checks) < 3:
        raise ValueError("Password must include at least three character classes")
    return password


def validate_plan(plan: str) -> str:
    if plan not in VALID_PLANS:
        raise ValueError("Invalid subscription plan")
    return plan


def validate_anime_status(status: str) -> str:
    if status not in VALID_ANIME_STATUSES:
        raise ValueError("Invalid anime status")
    return status


def validate_uuid(uuid_string: str | uuid.UUID) -> uuid.UUID:
    try:
        return uuid_string if isinstance(uuid_string, uuid.UUID) else uuid.UUID(str(uuid_string))
    except (ValueError, TypeError) as exc:
        raise ValueError("Invalid UUID format") from exc


def validate_media_reference(value: str) -> str:
    """Validate a local storage key used as a protected media reference."""
    if not value or len(value) > 500:
        raise ValueError("Invalid media reference")
    if "\x00" in value or ".." in value or value.startswith(("/", "\\")):
        raise ValueError("Invalid media reference")

    parsed = urlparse(value)
    if not parsed.scheme:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/=-]{0,499}", value):
            raise ValueError("Invalid media storage key")
        return value

    raise ValueError("External media URLs are not supported by this deployment")


def normalize_plain_text(text: str) -> str:
    """Normalize untrusted user text. Output encoding is handled at render time."""
    return (text or "").strip()


def sanitize_html(text: str) -> str:
    """Compatibility alias. Do not persist HTML-escaped values."""
    return normalize_plain_text(text)
