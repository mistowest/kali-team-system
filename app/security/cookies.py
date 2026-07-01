"""Cookie names and helpers for the browser session model."""
from __future__ import annotations

from fastapi import Request

from app.config.config import get_settings

LEGACY_ACCESS_COOKIE = "access_token"
LEGACY_REFRESH_COOKIE = "refresh_token"
LEGACY_CSRF_COOKIE = "csrf_token"
HOST_ACCESS_COOKIE = "__Host-access_token"
HOST_REFRESH_COOKIE = "__Host-refresh_token"
HOST_CSRF_COOKIE = "__Host-csrf_token"


def secure_cookie_mode() -> bool:
    settings = get_settings()
    return settings.ENVIRONMENT not in {"development", "local", "test"} and not settings.DEBUG


def access_cookie_name() -> str:
    return HOST_ACCESS_COOKIE if secure_cookie_mode() else LEGACY_ACCESS_COOKIE


def refresh_cookie_name() -> str:
    return HOST_REFRESH_COOKIE if secure_cookie_mode() else LEGACY_REFRESH_COOKIE


def csrf_cookie_name() -> str:
    return HOST_CSRF_COOKIE if secure_cookie_mode() else LEGACY_CSRF_COOKIE


def get_cookie_any(request: Request, primary: str, *legacy: str) -> str | None:
    """Compatibility helper for non-auth cleanup/migration only."""
    for name in (primary, *legacy):
        value = request.cookies.get(name)
        if value:
            return value
    return None


def get_cookie_strict(request: Request, primary: str) -> str | None:
    """Return only the current production cookie name. Legacy names are never accepted for authentication."""
    return request.cookies.get(primary)


def clear_auth_cookies(response) -> None:
    """Clear all current and legacy browser auth cookies."""
    secure = secure_cookie_mode()
    names = {
        access_cookie_name(),
        refresh_cookie_name(),
        csrf_cookie_name(),
        HOST_ACCESS_COOKIE,
        HOST_REFRESH_COOKIE,
        HOST_CSRF_COOKIE,
        LEGACY_ACCESS_COOKIE,
        LEGACY_REFRESH_COOKIE,
        LEGACY_CSRF_COOKIE,
    }
    for name in names:
        response.delete_cookie(
            name,
            path="/",
            secure=secure,
            samesite="strict",
            httponly=name != csrf_cookie_name() and "csrf" not in name.lower(),
        )
    response.delete_cookie(LEGACY_REFRESH_COOKIE, path="/api/v1/auth", secure=secure, samesite="strict", httponly=True)
