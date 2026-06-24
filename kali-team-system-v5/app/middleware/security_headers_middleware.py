"""
Security headers middleware.
Adds security headers to all responses.
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from app.config.config import settings

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware to add security headers to all responses."""

    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)

        # Security headers
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer-when-downgrade"

<<<<<<< HEAD:kali-team-system-v5/app/middleware/security_headers_middleware.py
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
=======
        # CSP - adjust based on your frontend setup
        # Since we're serving static files and possibly templates, we need appropriate CSP
        csp_policy = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self'; "
            "img-src 'self' data:; "
            "connect-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "frame-ancestors 'none'"
        )
        response.headers["Content-Security-Policy"] = csp_policy
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/middleware/security_headers_middleware.py

        # HSTS in production (when using HTTPS)
        # if settings.ENVIRONMENT == "production":
        #     response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        return response