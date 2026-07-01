"""Application-level IP blocking middleware driven by security signals."""
from __future__ import annotations

import logging
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.config.config import get_settings
from app.db.session import AsyncSessionLocal
from app.middleware.rate_limit_middleware import RateLimitMiddleware
from app.services.security_monitoring_service import SecurityMonitoringService

logger = logging.getLogger(__name__)


class SecurityBlockingMiddleware(BaseHTTPMiddleware):
    """Reject requests from temporarily or permanently blocked client IPs."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        settings = get_settings()
        if not settings.SECURITY_MONITORING_ENABLED:
            return await call_next(request)
        client_ip = RateLimitMiddleware._client_ip(request)
        try:
            async with AsyncSessionLocal() as session:
                block = await SecurityMonitoringService(session).is_ip_blocked(client_ip)
                await session.commit()
                if block:
                    return JSONResponse(status_code=403, content={"detail": "Request blocked by security policy"}, headers={"X-Security-Block": "active"})
        except Exception:
            logger.exception("security blocklist check failed")
            if settings.is_production_like:
                return JSONResponse(status_code=503, content={"detail": "Security policy temporarily unavailable"})
        return await call_next(request)
