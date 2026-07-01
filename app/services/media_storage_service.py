"""Media reference validation helpers."""
from __future__ import annotations

from typing import Any, Optional

from app.utils.validators import validate_media_reference


class MediaStorageService:
    """Validate protected media references without producing public direct URLs."""

    async def resolve_media_reference(self, media_path: Optional[str] = None, **kwargs: Any) -> str:
        ref = media_path
        if ref is None:
            for key in ("media_url", "file_path", "object_key", "path", "filename", "url", "video_url", "video_path"):
                if kwargs.get(key):
                    ref = str(kwargs[key])
                    break
        if not ref:
            raise ValueError("Missing media reference")
        return validate_media_reference(str(ref))
