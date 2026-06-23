"""
Rate limiting middleware.
Limits requests based on IP address and user ID.
"""

import time
from typing import Dict, Tuple
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.status import HTTP_429_TOO_MANY_REQUESTS
from app.config.config import settings

# In-memory storage for rate limiting (in production, use Redis)
_rate_limit_store: Dict[str, Tuple[int, float]] = {}

class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware to limit request rates."""

    def __init__(self, app, requests_per_minute: int = 60):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.window_size = 60  # seconds

    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for certain paths if needed
        if request.url.path in ["/docs", "/redoc", "/openapi.json"]:
            return await call_next(request)

        # Get client identifier (IP address)
        client_ip = request.client.host if request.client else "unknown"

        # For authenticated endpoints, we might want to use user ID instead
        # This would require extracting user from token, which is more complex
        # For now, we'll use IP-based limiting for all endpoints

        current_time = time.time()
        window_start = current_time - self.window_size

        # Clean old entries
        global _rate_limit_store
        _rate_limit_store = {
            k: v for k, v in _rate_limit_store.items()
            if v[1] > window_start
        }

        # Get current count for this IP
        if client_ip in _rate_limit_store:
            request_count, first_request_time = _rate_limit_store[client_ip]
            # If we're still in the same window
            if first_request_time > window_start:
                request_count += 1
                _rate_limit_store[client_ip] = (request_count, first_request_time)
            else:
                # Window expired, reset counter
                _rate_limit_store[client_ip] = (1, current_time)
        else:
            # First request in window
            _rate_limit_store[client_ip] = (1, current_time)

        # Check if limit exceeded
        if _rate_limit_store[client_ip][0] > self.requests_per_minute:
            return Response(
                content='{"detail": "Rate limit exceeded"}',
                status_code=HTTP_429_TOO_MANY_REQUESTS,
                media_type="application/json"
            )

        response: Response = await call_next(request)
        return response

# Specialized rate limiting for auth endpoints
class AuthRateLimitMiddleware(RateLimitMiddleware):
    """Stricter rate limiting for authentication endpoints."""

    def __init__(self, app):
        super().__init__(app, requests_per_minute=settings.AUTH_RATE_LIMIT_PER_MINUTE if hasattr(settings, 'AUTH_RATE_LIMIT_PER_MINUTE') else 5)

    async def dispatch(self, request: Request, call_next):
        # Apply stricter limits only to auth endpoints
        if request.url.path.startswith("/api/v1/auth/"):
            return await super().dispatch(request, call_next)
        return await call_next(request)