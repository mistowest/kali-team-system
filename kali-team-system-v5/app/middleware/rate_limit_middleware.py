"""
Rate limiting middleware to prevent abuse.
"""
from typing import Callable
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, JSONResponse
import time
from collections import defaultdict


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware that limits requests per client IP.

    Different limits for different endpoints:
    - Auth endpoints: More restrictive (5 attempts per minute)
    - Other endpoints: Less restrictive (100 requests per minute)
    """

    def __init__(
        self,
        app,
        auth_requests_per_minute: int = 5,
        general_requests_per_minute: int = 100
    ):
        """
        Initialize rate limiting middleware.

        Args:
            app: ASGI application
            auth_requests_per_minute: Max requests per minute for auth endpoints
            general_requests_per_minute: Max requests per minute for other endpoints
        """
        super().__init__(app)
        self.auth_requests_per_minute = auth_requests_per_minute
        self.general_requests_per_minute = general_requests_per_minute
        self.auth_requests = defaultdict(list)
        self.general_requests = defaultdict(list)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process incoming request and apply rate limiting.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware/handler in chain

        Returns:
            Response: HTTP response
        """
        client_ip = request.client.host if request.client else "unknown"
        path = request.url.path
        current_time = time.time()

        # Determine which rate limit to apply
        is_auth_endpoint = path.startswith("/api/v1/auth/")
        requests_per_minute = (
            self.auth_requests_per_minute if is_auth_endpoint
            else self.general_requests_per_minute
        )
        request_tracker = (
            self.auth_requests if is_auth_endpoint
            else self.general_requests
        )

        # Clean old requests (older than 1 minute)
        request_tracker[client_ip] = [
            req_time for req_time in request_tracker[client_ip]
            if current_time - req_time < 60
        ]

        # Check if rate limit exceeded
        if len(request_tracker[client_ip]) >= requests_per_minute:
            return JSONResponse(
                status_code=429,
                content={
                    "success": False,
                    "message": "Rate limit exceeded",
                    "data": None,
                    "errors": ["Too many requests, please try again later."]
                }
            )

        # Add current request time
        request_tracker[client_ip].append(current_time)

        # Process request
        response = await call_next(request)
        return response