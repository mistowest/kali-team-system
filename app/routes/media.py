"""Protected media endpoints."""
from __future__ import annotations

from pathlib import Path
from collections import OrderedDict
import mimetypes
import posixpath
import re
from threading import RLock
from urllib.parse import quote, unquote
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse, PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.config import get_settings
from app.db.session import get_db_session
from app.middleware.rate_limit_middleware import RateLimitMiddleware
from app.models.user_model import User
from app.repo.audit_repo import AuditRepository
from app.repo.episode_repo import EpisodeRepository
from app.security.dependencies import get_current_user, get_user_role_name
from app.services.episode_service import EpisodeService
from app.services.media_storage_service import MediaStorageService
from app.services.redis_client import get_redis_client
from app.utils.validators import validate_media_reference, validate_uuid

router = APIRouter()
_MEMORY_MEDIA_BUCKETS: dict[str, list[float]] = {}
_HLS_PLAYLIST_CACHE: "OrderedDict[tuple[str, int, int, str], tuple[str, set[str]]]" = OrderedDict()
_HLS_PLAYLIST_CACHE_LOCK = RLock()
HLS_SEGMENT_SUFFIXES = {".ts", ".m4s", ".aac", ".mp4"}


def _safe_media_path(media_path: str) -> Path:
    validate_media_reference(media_path)
    settings = get_settings()
    media_root = Path(settings.MEDIA_ROOT).resolve()
    candidate = (media_root / media_path).resolve()
    if media_root != candidate and media_root not in candidate.parents:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid media path")
    return candidate


def _validate_range_header(request: Request) -> None:
    range_header = request.headers.get("range")
    if not range_header:
        return
    settings = get_settings()
    # FileResponse receives the original Range header, so open-ended ranges such
    # as bytes=0- are rejected instead of being internally capped only in
    # validation. This keeps the range actually served bounded by the header.
    match = re.fullmatch(r"bytes=(\d+)-(\d+)", range_header.strip())
    if not match:
        raise HTTPException(status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE, detail="Invalid or unbounded Range header")
    start = int(match.group(1))
    end = int(match.group(2))
    if end < start or (end - start + 1) > settings.MEDIA_MAX_RANGE_BYTES:
        raise HTTPException(status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE, detail="Requested media range is too large")


async def _check_media_rate_limit(request: Request, user: User, episode_id: UUID, *, bucket: str = "stream") -> None:
    settings = get_settings()
    if bucket == "playlist":
        limit = settings.MEDIA_PLAYLIST_RATE_LIMIT_PER_MINUTE
    elif bucket == "segment":
        limit = settings.MEDIA_SEGMENT_RATE_LIMIT_PER_MINUTE
    else:
        limit = settings.MEDIA_STREAM_RATE_LIMIT_PER_MINUTE
    key = f"media:{bucket}:{user.id}:{episode_id}:{RateLimitMiddleware._client_ip(request)}"
    redis = get_redis_client()
    if redis is not None:
        try:
            count = await redis.incr(key)
            if count == 1:
                await redis.expire(key, 60)
            if int(count) > limit:
                raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many media requests")
            return
        except HTTPException:
            raise
        except Exception as exc:
            if settings.REQUIRE_REDIS_RATE_LIMIT or settings.is_production_like:
                raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Media rate limit backend unavailable") from exc
    import time
    now = time.time()
    bucket = [ts for ts in _MEMORY_MEDIA_BUCKETS.get(key, []) if now - ts < 60]
    if len(bucket) >= limit:
        _MEMORY_MEDIA_BUCKETS[key] = bucket
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many media requests")
    bucket.append(now)
    _MEMORY_MEDIA_BUCKETS[key] = bucket


def _validate_hls_segment_reference(segment_ref: str, playlist_file: Path, media_root: Path, *, require_exists: bool) -> tuple[str, Path]:
    """Return normalized playlist-relative segment path and resolved file path."""
    decoded = unquote(segment_ref).strip()
    if (
        not decoded
        or "\x00" in decoded
        or "\\" in decoded
        or "://" in decoded
        or decoded.startswith(("/", "\\"))
        or "?" in decoded
        or "#" in decoded
    ):
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Unsafe HLS segment reference")
    normalized = posixpath.normpath(decoded)
    if normalized in {".", ".."} or normalized.startswith("../") or decoded != normalized:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Unsafe HLS segment reference")
    candidate = (playlist_file.parent / normalized).resolve()
    if media_root != candidate and media_root not in candidate.parents:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Unsafe HLS segment reference")
    if playlist_file.parent != candidate.parent and playlist_file.parent not in candidate.parents:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Unsafe HLS segment reference")
    if candidate.suffix.lower() not in HLS_SEGMENT_SUFFIXES:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Unsupported HLS segment type")
    if require_exists and not candidate.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found")
    return normalized, candidate



def _rewrite_hls_uri_tag(line: str, playlist_file: Path, media_root: Path, episode_id: UUID, allowed_segments: set[str]) -> str:
    """Rewrite supported same-directory URI= attributes through the authenticated segment endpoint."""
    if not line.upper().startswith("#EXT-X-MAP"):
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Unsupported HLS URI tag")
    match = re.search(r'URI\s*=\s*("[^"]+"|[^,]+)', line, flags=re.IGNORECASE)
    if not match:
        return line
    raw_uri = match.group(1).strip()
    if raw_uri.startswith('"') and raw_uri.endswith('"'):
        raw_uri = raw_uri[1:-1]
    normalized, _ = _validate_hls_segment_reference(raw_uri, playlist_file, media_root, require_exists=False)
    allowed_segments.add(normalized)
    rewritten_uri = f"/api/v1/media/episodes/{episode_id}/segments/{quote(normalized, safe='/')}"
    return line[:match.start()] + f'URI="{rewritten_uri}"' + line[match.end():]

def _parse_hls_playlist(playlist_file: Path, media_root: Path, episode_id: UUID) -> tuple[str, set[str]]:
    """Validate a supported HLS subset and return rewritten playlist plus segment allowlist."""
    if playlist_file.stat().st_size > 1_048_576:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Playlist too large")
    text = playlist_file.read_text(encoding="utf-8", errors="strict")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "#EXTM3U":
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Invalid HLS playlist")
    rewritten: list[str] = []
    allowed_segments: set[str] = set()
    for raw in lines:
        line = raw.strip()
        if not line:
            rewritten.append(raw)
            continue
        if line.startswith("#"):
            if re.search(r"\bURI\s*=", line, flags=re.IGNORECASE):
                rewritten.append(_rewrite_hls_uri_tag(line, playlist_file, media_root, episode_id, allowed_segments))
            else:
                rewritten.append(raw)
            continue
        normalized, _ = _validate_hls_segment_reference(line, playlist_file, media_root, require_exists=False)
        allowed_segments.add(normalized)
        rewritten.append(f"/api/v1/media/episodes/{episode_id}/segments/{quote(normalized, safe='/')}")
    return "\n".join(rewritten) + "\n", allowed_segments


def _cached_hls_playlist(playlist_file: Path, media_root: Path, episode_id: UUID) -> tuple[str, set[str]]:
    """Return parsed playlist data cached by path, size and mtime."""
    stat = playlist_file.stat()
    key = (str(playlist_file), int(stat.st_mtime_ns), int(stat.st_size), str(episode_id))
    with _HLS_PLAYLIST_CACHE_LOCK:
        cached = _HLS_PLAYLIST_CACHE.get(key)
        if cached is not None:
            _HLS_PLAYLIST_CACHE.move_to_end(key)
            return cached
    parsed = _parse_hls_playlist(playlist_file, media_root, episode_id)
    with _HLS_PLAYLIST_CACHE_LOCK:
        _HLS_PLAYLIST_CACHE[key] = parsed
        _HLS_PLAYLIST_CACHE.move_to_end(key)
        while len(_HLS_PLAYLIST_CACHE) > 256:
            _HLS_PLAYLIST_CACHE.popitem(last=False)
    return parsed


def _rewrite_hls_playlist(playlist_file: Path, media_root: Path, episode_id: UUID) -> str:
    """Validate HLS and rewrite segment URLs to authenticated segment endpoint."""
    rewritten, _ = _cached_hls_playlist(playlist_file, media_root, episode_id)
    return rewritten


@router.get("/episodes/{episode_id}/content")
async def get_episode_media(
    episode_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    """Serve episode media after rechecking authenticated entitlement on every request."""
    try:
        eid: UUID = validate_uuid(episode_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid episode ID") from exc

    # The concrete media type is not known until the episode is loaded. Enforce
    # the range syntax early, then apply a playlist/file-specific rate limit below.
    _validate_range_header(request)

    episode_repo = EpisodeRepository(session)
    audit_repo = AuditRepository(session)
    service = EpisodeService(episode_repo=episode_repo, audit_repo=audit_repo, media_storage_service=MediaStorageService())
    episode = await episode_repo.get(eid)
    if not episode:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found")

    if not await service.can_watch_episode(episode, current_user.tipo_plano, get_user_role_name(current_user), current_user.plan_expires_at):
        await audit_repo.log_security_event_durable(
            event_type="media_stream_denied",
            severity="medium",
            table_name="episodes",
            operation="READ",
            executing_user=current_user.id,
            client_addr=RateLimitMiddleware._client_ip(request),
            details={"episode_id": str(eid)},
        )
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found")

    parsed_ref = episode.url_midia_protegida
    if parsed_ref.startswith(("https://", "s3://")):
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="External media proxy is not configured")

    media_file = _safe_media_path(parsed_ref)
    if not media_file.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found")

    settings = get_settings()
    suffix = media_file.suffix.lower()
    if suffix not in {ext.lower() for ext in settings.MEDIA_ALLOWED_EXTENSIONS}:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Unsupported media type")
    guessed_mime, _ = mimetypes.guess_type(str(media_file))
    if not guessed_mime or guessed_mime not in set(settings.MEDIA_ALLOWED_MIME_TYPES):
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Unsupported media type")

    await _check_media_rate_limit(request, current_user, eid, bucket="playlist" if suffix == ".m3u8" else "stream")

    await audit_repo.log_security_event(
        event_type="media_stream_granted",
        severity="low",
        table_name="episodes",
        operation="READ",
        executing_user=current_user.id,
        client_addr=RateLimitMiddleware._client_ip(request),
        details={"episode_id": str(eid)},
    )

    if suffix == ".m3u8":
        playlist_text = _rewrite_hls_playlist(media_file, Path(settings.MEDIA_ROOT).resolve(), eid)
        response = PlainTextResponse(playlist_text, media_type="application/vnd.apple.mpegurl")
    else:
        response = FileResponse(media_file, media_type=guessed_mime)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Content-Disposition", f'inline; filename="{media_file.name}"')
    response.headers.setdefault("Cache-Control", "private, no-store")
    return response


@router.get("/episodes/{episode_id}/segments/{segment_path:path}")
async def get_episode_hls_segment(
    episode_id: str,
    segment_path: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    """Serve an HLS segment after rechecking entitlement and playlist membership."""
    try:
        eid: UUID = validate_uuid(episode_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid episode ID") from exc

    await _check_media_rate_limit(request, current_user, eid, bucket="segment")
    _validate_range_header(request)

    episode_repo = EpisodeRepository(session)
    audit_repo = AuditRepository(session)
    service = EpisodeService(episode_repo=episode_repo, audit_repo=audit_repo, media_storage_service=MediaStorageService())
    episode = await episode_repo.get(eid)
    if not episode or not await service.can_watch_episode(episode, current_user.tipo_plano, get_user_role_name(current_user), current_user.plan_expires_at):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found")

    playlist_ref = episode.url_midia_protegida
    if playlist_ref.startswith(("https://", "s3://")):
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="External media proxy is not configured")
    playlist_file = _safe_media_path(playlist_ref)
    if playlist_file.suffix.lower() != ".m3u8" or not playlist_file.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found")

    media_root = Path(get_settings().MEDIA_ROOT).resolve()
    _, allowed_segments = _cached_hls_playlist(playlist_file, media_root, eid)
    try:
        normalized_segment, segment_file = _validate_hls_segment_reference(segment_path, playlist_file, media_root, require_exists=True)
    except HTTPException as exc:
        if exc.status_code == status.HTTP_415_UNSUPPORTED_MEDIA_TYPE:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid segment path") from exc
        raise
    if normalized_segment not in allowed_segments:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found")

    guessed_mime, _ = mimetypes.guess_type(str(segment_file))
    if not guessed_mime:
        guessed_mime = "application/octet-stream"
    response = FileResponse(segment_file, media_type=guessed_mime)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Content-Disposition", f'inline; filename="{segment_file.name}"')
    response.headers.setdefault("Cache-Control", "private, no-store")
    return response


@router.get("/{media_path:path}")
async def get_signed_media(media_path: str):
    """Legacy direct media URLs are disabled to avoid bearer-style signed URL leakage."""
    raise HTTPException(status_code=status.HTTP_410_GONE, detail="Signed media URLs are disabled")
