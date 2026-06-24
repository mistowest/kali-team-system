"""Local media storage service used by episode endpoints.

This implementation keeps the API bootable in local/Docker environments and
returns deterministic signed-style URLs without requiring S3/CDN credentials.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import time
from typing import Any, Optional
from urllib.parse import quote


class MediaStorageService:
    """Generate local signed-style media URLs."""

    def __init__(self) -> None:
        self.media_base_url = os.getenv("MEDIA_BASE_URL", "/media").rstrip("/")
        self.signing_secret = os.getenv("MEDIA_SIGNING_SECRET", "dev-media-secret")
        self.default_expires_in = int(os.getenv("MEDIA_URL_EXPIRES_IN", "3600"))

    async def generate_signed_url(self, media_path: Optional[str] = None, expires_in: Optional[int] = None, **kwargs: Any) -> dict[str, Any]:
        expires = int(time.time()) + int(expires_in or self.default_expires_in)

        ref = media_path
        if ref is None:
            for key in ("media_url", "file_path", "object_key", "path", "filename", "url", "video_url", "video_path"):
                if kwargs.get(key):
                    ref = str(kwargs[key])
                    break

        if not ref:
            return {"url": None, "signed_url": None, "expires_at": expires, "expires_in": int(expires_in or self.default_expires_in)}

        ref = str(ref)
        if ref.startswith(("http://", "https://")):
            url = ref
        else:
            url = f"{self.media_base_url}/{quote(ref.lstrip('/'))}"

        payload = f"{url}:{expires}".encode()
        token = hmac.new(self.signing_secret.encode(), payload, hashlib.sha256).hexdigest()
        sep = "&" if "?" in url else "?"
        signed_url = f"{url}{sep}expires={expires}&token={token}"
        return {"url": url, "signed_url": signed_url, "expires_at": expires, "expires_in": int(expires_in or self.default_expires_in)}
