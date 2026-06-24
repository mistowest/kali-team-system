"""
Security headers middleware to add protective HTTP headers.
"""
from typing import Callable
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add security headers to all HTTP responses.
    """

    async def dispatch(
        self, request: Request, call_next: Callable
    ) -> Response:
        """
        Process incoming request and add security headers.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware/handler in chain

        Returns:
            Response: HTTP response with security headers
        """
        response = await call_next(request)

        # Add security headers
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer-when-downgrade"
        response.headers["X-XSS-Protection"] = "1; mode=block"

        # Content Security Policy.
        # The application serves rendered HTML plus local CSS/JS assets.
        # A `default-src 'none'` policy blocks the frontend styles/scripts even
        # when /static files return 200 OK, so we allow same-origin assets.
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob:; "
            "font-src 'self' data:; "
            "connect-src 'self' http://localhost:8000 http://localhost:4321; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "frame-ancestors 'none';"
        )

        # HSTS would be added by reverse proxy in production
        # response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        return response