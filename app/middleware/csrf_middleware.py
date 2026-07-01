"""Signed double-submit CSRF protection for cookie-authenticated browser requests."""
from __future__ import annotations

import hashlib
import hmac
from urllib.parse import urlparse

from fastapi import status
from jose import JWTError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.config.config import get_settings
from app.security.cookies import (
    access_cookie_name,
    refresh_cookie_name,
    get_cookie_strict,
)
from app.security.jwt_handler import decode_access_token, decode_refresh_token

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
LOGIN_CSRF_PATHS = {"/api/v1/auth/login", "/api/v1/auth/register", "/api/v1/auth/password/reset/request"}
PUBLIC_TOKEN_PATHS = {"/api/v1/auth/verify-email", "/api/v1/auth/password/reset/confirm"}


def _csrf_signature(session_jti: str, nonce: str) -> str:
    settings = get_settings()
    payload = f"{session_jti}:{nonce}".encode("utf-8")
    return hmac.new(settings.CSRF_SIGNING_SECRET.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def make_csrf_token(session_jti: str, nonce: str) -> str:
    return f"{nonce}.{_csrf_signature(session_jti, nonce)}"


def _session_jti_from_cookie(request: Request) -> str | None:
    refresh_cookie = get_cookie_strict(request, refresh_cookie_name())
    if refresh_cookie:
        try:
            return str(decode_refresh_token(refresh_cookie).get("jti") or "") or None
        except JWTError:
            pass
    access_cookie = get_cookie_strict(request, access_cookie_name())
    if access_cookie:
        try:
            return str(decode_access_token(access_cookie).get("jti") or "") or None
        except JWTError:
            pass
    return None


def _valid_csrf_token(token: str, session_jti: str) -> bool:
    try:
        nonce, supplied_sig = token.split(".", 1)
    except ValueError:
        return False
    if not nonce or len(nonce) > 128 or not supplied_sig:
        return False
    expected = _csrf_signature(session_jti, nonce)
    return hmac.compare_digest(supplied_sig, expected)


def _same_origin(request: Request) -> bool:
    """Validate Origin/Referer against the canonical public origin."""
    supplied = request.headers.get("origin") or request.headers.get("referer")
    if not supplied:
        return False
    try:
        supplied_parsed = urlparse(supplied)
        canonical = urlparse(get_settings().PUBLIC_BASE_URL)
    except Exception:
        return False
    if not supplied_parsed.scheme or not supplied_parsed.netloc:
        return False
    supplied_origin = f"{supplied_parsed.scheme}://{supplied_parsed.netloc}"
    canonical_origin = f"{canonical.scheme}://{canonical.netloc}"
    if get_settings().is_production_like and supplied_parsed.scheme != "https":
        return False
    return hmac.compare_digest(supplied_origin, canonical_origin)


class CSRFMiddleware(BaseHTTPMiddleware):
    """Require CSRF controls on unsafe browser requests."""

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.method.upper() not in UNSAFE_METHODS:
            return await call_next(request)

        if request.url.path in LOGIN_CSRF_PATHS or request.url.path in PUBLIC_TOKEN_PATHS:
            if not _same_origin(request):
                return JSONResponse({"detail": "CSRF origin validation failed"}, status_code=status.HTTP_403_FORBIDDEN)
            content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
            if request.url.path == "/api/v1/auth/login":
                allowed_content_types = {"application/x-www-form-urlencoded", "multipart/form-data", "application/json"}
            else:
                allowed_content_types = {"application/json"}
            if content_type not in allowed_content_types:
                return JSONResponse({"detail": "Unsupported content type"}, status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE)
            return await call_next(request)

        uses_cookie_auth = bool(
            get_cookie_strict(request, access_cookie_name())
            or get_cookie_strict(request, refresh_cookie_name())
        )
        if not uses_cookie_auth:
            return await call_next(request)

        header_token = request.headers.get("X-CSRF-Token")
        session_jti = _session_jti_from_cookie(request)
        if not header_token or not session_jti or not _valid_csrf_token(header_token, session_jti):
            return JSONResponse(
                {"detail": "CSRF validation failed"},
                status_code=status.HTTP_403_FORBIDDEN,
            )

        return await call_next(request)
