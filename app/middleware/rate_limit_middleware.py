"""Rate limiting middleware with trusted-proxy handling and optional Redis backend."""
from __future__ import annotations

import ipaddress
import time
from collections import defaultdict
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.config.config import get_settings
from app.services.redis_client import get_redis_client


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Limit requests per client and path class.

    Production must use Redis. In-memory fallback is restricted to development,
    local and test environments to prevent multi-worker bypass in production.
    """

    def __init__(self, app, auth_requests_per_minute: int | None = None, general_requests_per_minute: int | None = None):
        super().__init__(app)
        settings = get_settings()
        self.settings = settings
        self.auth_requests_per_minute = auth_requests_per_minute or settings.AUTH_RATE_LIMIT_PER_MINUTE
        self.general_requests_per_minute = general_requests_per_minute or settings.GENERAL_RATE_LIMIT_PER_MINUTE
        self.media_requests_per_minute = settings.MEDIA_GLOBAL_RATE_LIMIT_PER_MINUTE
        self.requests = defaultdict(list)
        self.redis = get_redis_client()
        if settings.REQUIRE_REDIS_RATE_LIMIT and self.redis is None:
            raise RuntimeError("Redis rate limit backend is required but redis is unavailable")
        if settings.is_production_like and self.redis is None:
            raise RuntimeError("Production-like environments refuse to start without Redis-backed rate limiting")

    @staticmethod
    def _remote_is_trusted(request: Request) -> bool:
        settings = get_settings()
        if not settings.TRUST_PROXY_HEADERS:
            return False
        remote = request.client.host if request.client else None
        if not remote:
            return False
        try:
            remote_ip = ipaddress.ip_address(remote)
        except ValueError:
            return False
        for trusted in settings.TRUSTED_PROXY_IPS:
            try:
                if remote_ip in ipaddress.ip_network(trusted, strict=False):
                    return True
            except ValueError:
                continue
        return False

    @classmethod
    def _client_ip(cls, request: Request) -> str:
        if cls._remote_is_trusted(request):
            forwarded_for_raw = request.headers.get("x-forwarded-for", "").strip()
            # The bundled Nginx is configured to overwrite X-Forwarded-For with
            # exactly one client IP. A comma-separated chain means an upstream
            # proxy failed to sanitize client-supplied values, so fail closed to
            # the socket peer instead of trusting attacker-controlled positions.
            if forwarded_for_raw and "," not in forwarded_for_raw:
                try:
                    return str(ipaddress.ip_address(forwarded_for_raw))
                except ValueError:
                    pass
        return request.client.host if request.client else "unknown"

    @classmethod
    def _client_key(cls, request: Request) -> str:
        client_ip = cls._client_ip(request)
        path = request.url.path
        if path.startswith("/api/v1/auth/"):
            path_class = "auth"
        elif path.startswith("/api/v1/media/"):
            # Media routes have their own per-user/per-episode buckets. Keep a
            # broader global media bucket so HLS playback is not throttled by
            # the lower general API limit before the route-specific segment
            # limiter can apply.
            path_class = "media"
        else:
            path_class = "general"
        return f"{path_class}:{client_ip}"

    async def _redis_hit(self, key: str, limit: int) -> tuple[bool, int]:
        if self.redis is None:
            return False, limit
        redis_key = f"rate:{key}"
        try:
            count = await self.redis.incr(redis_key)
            if count == 1:
                await self.redis.expire(redis_key, 60)
        except Exception as exc:
            if self.settings.REQUIRE_REDIS_RATE_LIMIT or self.settings.is_production_like:
                raise RuntimeError("Redis rate limit backend unavailable") from exc
            return self._memory_hit(key, limit)
        remaining = max(limit - int(count), 0)
        return int(count) > limit, remaining

    def _memory_hit(self, key: str, limit: int) -> tuple[bool, int]:
        current_time = time.time()
        bucket = [ts for ts in self.requests[key] if current_time - ts < 60]
        self.requests[key] = bucket
        if len(bucket) >= limit:
            return True, 0
        bucket.append(current_time)
        return False, max(limit - len(bucket), 0)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        key = self._client_key(request)
        if key.startswith("auth:"):
            limit = self.auth_requests_per_minute
        elif key.startswith("media:"):
            limit = self.media_requests_per_minute
        else:
            limit = self.general_requests_per_minute
        try:
            limited, remaining = await self._redis_hit(key, limit) if self.redis is not None else self._memory_hit(key, limit)
        except RuntimeError:
            return JSONResponse(status_code=503, content={"detail": "Rate limit backend unavailable"})

        if limited:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests, please try again later."},
                headers={"Retry-After": "60"},
            )

        response = await call_next(request)
        response.headers.setdefault("X-RateLimit-Limit", str(limit))
        response.headers.setdefault("X-RateLimit-Remaining", str(remaining))
        return response
