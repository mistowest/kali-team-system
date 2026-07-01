"""Reject oversized request bodies before application handlers run."""
from __future__ import annotations

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.config.config import get_settings


class RequestSizeLimitMiddleware:
    """ASGI body-size guard that catches Content-Length and chunked bodies.

    The middleware buffers only up to MAX_REQUEST_BODY_BYTES plus one byte. This
    application does not support large uploads through the API, so pre-reading a
    small bounded body is acceptable and avoids chunked bypass.
    """

    def __init__(self, app: ASGIApp, max_body_bytes: int | None = None):
        self.app = app
        self.max_body_bytes = max_body_bytes if max_body_bytes is not None else get_settings().MAX_REQUEST_BODY_BYTES

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers") or [])
        content_length_raw = headers.get(b"content-length")
        if content_length_raw:
            try:
                if int(content_length_raw.decode("ascii")) > self.max_body_bytes:
                    await JSONResponse({"detail": "Request body too large"}, status_code=413)(scope, receive, send)
                    return
            except ValueError:
                await JSONResponse({"detail": "Invalid Content-Length"}, status_code=400)(scope, receive, send)
                return

        buffered: list[Message] = []
        total = 0
        more_body = True
        while more_body:
            message = await receive()
            buffered.append(message)
            if message["type"] == "http.request":
                total += len(message.get("body", b"") or b"")
                if total > self.max_body_bytes:
                    await JSONResponse({"detail": "Request body too large"}, status_code=413)(scope, receive, send)
                    return
                more_body = bool(message.get("more_body", False))
            else:
                more_body = False

        iterator = iter(buffered)

        async def replay_receive() -> Message:
            try:
                return next(iterator)
            except StopIteration:
                return {"type": "http.request", "body": b"", "more_body": False}

        await self.app(scope, replay_receive, send)
