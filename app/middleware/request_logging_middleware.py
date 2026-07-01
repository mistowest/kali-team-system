"""
Request logging middleware for structured, low-leakage request telemetry.
"""
from __future__ import annotations

import json
import logging
import time
import uuid
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.middleware.rate_limit_middleware import RateLimitMiddleware

logger = logging.getLogger("calangotube.request")

SENSITIVE_QUERY_KEYS = {
    "token", "access_token", "refresh_token", "password", "senha", "passwd", "pwd", "secret", "key", "api_key",
    "apikey", "authorization", "auth", "session", "cookie", "csrf", "otp", "mfa", "code", "signature", "signed-url",
    "expires", "credential", "credentials", "private_key", "client_secret", "media_token",
}


def _redact_query(query_params) -> dict[str, str]:
    redacted = {}
    for key, value in query_params.items():
        key_l = key.lower()
        redacted[key] = "[REDACTED]" if any(marker in key_l for marker in SENSITIVE_QUERY_KEYS) else value
    return redacted


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log request metadata without logging bodies or sensitive tokens."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = str(uuid.uuid4())
        start_time = time.time()
        request.state.request_id = request_id
        response: Response | None = None
        status_code: int | str = "unhandled"
        error_type: str | None = None
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        except Exception as exc:
            error_type = exc.__class__.__name__
            raise
        finally:
            process_time = time.time() - start_time
            log_entry = {
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "query_params": _redact_query(request.query_params),
                "client_host": RateLimitMiddleware._client_ip(request),
                "status_code": status_code,
                "error_type": error_type,
                "process_time_ms": round(process_time * 1000, 2),
            }
            logger.info(json.dumps(log_entry, ensure_ascii=False, separators=(",", ":")))
            if response is not None:
                response.headers["X-Request-ID"] = request_id
