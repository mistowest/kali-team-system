"""Shared Redis client lifecycle helpers.

The application uses Redis for controls that should be distributed across
workers and instances. This module prevents per-request client creation and
makes failure handling explicit.
"""
from __future__ import annotations

from typing import Any

from app.config.config import get_settings

try:  # pragma: no cover - optional runtime dependency in local tests
    from redis.asyncio import Redis
except Exception:  # pragma: no cover
    Redis = None  # type: ignore[assignment]

_client: Any | None = None


def redis_available() -> bool:
    return Redis is not None


def get_redis_client() -> Any | None:
    """Return a process-wide Redis client, or None when redis is unavailable."""
    global _client
    if Redis is None:
        return None
    if _client is None:
        settings = get_settings()
        _client = Redis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=1.0,
            socket_timeout=1.0,
            health_check_interval=30,
        )
    return _client


async def ping_redis_or_raise() -> None:
    """Verify Redis connectivity during startup when required by policy."""
    settings = get_settings()
    client = get_redis_client()
    if client is None:
        if settings.REQUIRE_REDIS_RATE_LIMIT or settings.is_production_like:
            raise RuntimeError("Redis client is required but redis package is unavailable")
        return
    try:
        await client.ping()
    except Exception as exc:
        if settings.REQUIRE_REDIS_RATE_LIMIT or settings.is_production_like:
            raise RuntimeError("Redis rate limit backend is required but unavailable") from exc


async def close_redis_client() -> None:
    """Close the shared Redis client on application shutdown."""
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None
