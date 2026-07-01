"""
Security headers middleware.
"""
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.config.config import get_settings


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add protective HTTP headers to all responses."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        settings = get_settings()
        response = await call_next(request)

        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=()"
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        connect_src = "'self'"
        if "Content-Security-Policy" not in response.headers:
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "script-src 'self'; "
                "style-src 'self'; "
                "img-src 'self' data: blob:; "
                "media-src 'self' blob:; "
                "font-src 'self' data:; "
                f"connect-src {connect_src}; "
                "object-src 'none'; "
                "base-uri 'self'; "
                "frame-ancestors 'none'; "
                "form-action 'self'; "
                + ("upgrade-insecure-requests;" if settings.is_production_like else "")
            )
        proto = request.headers.get("x-forwarded-proto", "") if settings.TRUST_PROXY_HEADERS else ""
        if settings.FORCE_HSTS or request.url.scheme == "https" or proto == "https":
            hsts = "max-age=31536000; includeSubDomains"
            if settings.HSTS_PRELOAD:
                hsts += "; preload"
            response.headers["Strict-Transport-Security"] = hsts
        return response
