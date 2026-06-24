"""
Request logging middleware for structured logging.
"""
import uuid
import time
import json
from typing import Callable
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware to log requests and responses in structured JSON format.
    """

    async def dispatch(
        self, request: Request, call_next: Callable
    ) -> Response:
        """
        Process incoming request and log request/response details.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware/handler in chain

        Returns:
            Response: HTTP response
        """
        # Generate request ID for tracing
        request_id = str(uuid.uuid4())
        start_time = time.time()

        # Extract request details
        method = request.method
        path = request.url.path
        query_params = str(request.url.query)
        client_host = request.client.host if request.client else "unknown"

        # Process request
        response = await call_next(request)

        # Calculate processing time
        process_time = time.time() - start_time

        # Prepare log entry
        log_entry = {
            "request_id": request_id,
            "method": method,
            "path": path,
            "query_params": query_params,
            "client_host": client_host,
            "status_code": response.status_code,
            "process_time_ms": round(process_time * 1000, 2)
        }

        # In a real implementation, we would send this to a logging system
        # For now, we'll just print it (in production, use proper logging)
        # print(json.dumps(log_entry))

        # Add request ID to response headers for tracing
        response.headers["X-Request-ID"] = request_id

        return response