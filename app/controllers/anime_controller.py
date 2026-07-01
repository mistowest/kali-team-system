"""
Anime controller handling anime-related HTTP endpoints.
"""
from __future__ import annotations

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.middleware.rate_limit_middleware import RateLimitMiddleware
from app.models.schemas.anime_schemas import AnimeCreate, AnimeResponse, AnimeUpdate
from app.models.schemas.auth_schemas import HTTPErrorResponse
from app.models.schemas.episode_schemas import EpisodePublicResponse
from app.models.user_model import User
from app.repo.anime_repo import AnimeRepository
from app.repo.audit_repo import AuditRepository
from app.security.dependencies import get_current_user, require_role
from app.security.honeypot_catalog import BAIT_ANIME_IDS, BAIT_ANIME_SLUGS
from app.services.anime_service import AnimeService
from app.services.security_monitoring_service import SecurityMonitoringService
from app.utils.validators import validate_anime_status, validate_uuid


router = APIRouter()



def _is_bait_anime_identifier(value: str) -> bool:
    normalized = value.strip().lower()
    return normalized in BAIT_ANIME_IDS or normalized in BAIT_ANIME_SLUGS


async def _record_bait_anime_access(request: Request, session: AsyncSession, supplied_identifier: str, route_kind: str) -> None:
    await SecurityMonitoringService(session).record_signal(
        event_type="bait_anime_access_attempt",
        severity="high",
        client_addr=RateLimitMiddleware._client_ip(request),
        details={
            "source": "club_penguin_style_bait_anime",
            "bait_kind": "unlisted_unclaimable_anime",
            "supplied_identifier": supplied_identifier[:120],
            "route_kind": route_kind,
            "path": request.url.path,
            "user_agent": request.headers.get("user-agent"),
        },
        auto_block=True,
    )


def get_anime_service(session: AsyncSession = Depends(get_db_session)) -> AnimeService:
    anime_repo = AnimeRepository(session)
    audit_repo = AuditRepository(session)
    return AnimeService(anime_repo=anime_repo, audit_repo=audit_repo)


def _anime_id(value: str) -> UUID:
    try:
        return validate_uuid(value)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid anime ID") from exc


@router.post(
    "/",
    response_model=AnimeResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role("content_manager", "super_admin"))],
    responses={400: {"model": HTTPErrorResponse}, 403: {"model": HTTPErrorResponse}},
)
async def create_anime(
    request: Request,
    anime_data: AnimeCreate,
    anime_service: AnimeService = Depends(get_anime_service),
    current_user: User = Depends(get_current_user),
):
    """Create a new anime. Requires content_manager or super_admin."""
    anime = await anime_service.create_anime(anime_data.model_dump(), actor_id=current_user.id, client_addr=RateLimitMiddleware._client_ip(request))
    return AnimeResponse.model_validate(anime)


@router.get("/", response_model=List[AnimeResponse])
async def get_animes(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    anime_service: AnimeService = Depends(get_anime_service),
):
    """Get public anime. Defaults to available content only."""
    if status_filter:
        validate_anime_status(status_filter)
        if status_filter != "available":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Use administrative listing for non-public statuses")
    animes = await anime_service.get_animes(skip=skip, limit=limit, status=status_filter)
    return [AnimeResponse.model_validate(anime) for anime in animes]


@router.get(
    "/admin/all",
    response_model=List[AnimeResponse],
    dependencies=[Depends(require_role("content_manager", "super_admin"))],
    responses={403: {"model": HTTPErrorResponse}},
)
async def get_animes_admin(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    status_filter: Optional[str] = Query(None, alias="status"),
    anime_service: AnimeService = Depends(get_anime_service),
):
    """Administrative anime listing, including non-public statuses."""
    if status_filter:
        validate_anime_status(status_filter)
    animes = await anime_service.get_animes_admin(skip=skip, limit=limit, status=status_filter)
    return [AnimeResponse.model_validate(anime) for anime in animes]


@router.get(
    "/{anime_id}",
    response_model=AnimeResponse,
    responses={400: {"model": HTTPErrorResponse}, 404: {"model": HTTPErrorResponse}},
)
async def get_anime(request: Request, anime_id: str, anime_service: AnimeService = Depends(get_anime_service)):
    """Get anime by ID."""
    if _is_bait_anime_identifier(anime_id):
        await _record_bait_anime_access(request, anime_service.anime_repo.session, anime_id, "anime_detail")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Anime not found")
    anime = await anime_service.get_anime(_anime_id(anime_id))
    if not anime:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Anime not found")
    return AnimeResponse.model_validate(anime)


@router.put(
    "/{anime_id}",
    response_model=AnimeResponse,
    dependencies=[Depends(require_role("content_manager", "super_admin"))],
    responses={400: {"model": HTTPErrorResponse}, 403: {"model": HTTPErrorResponse}, 404: {"model": HTTPErrorResponse}},
)
async def update_anime(
    request: Request,
    anime_id: str,
    anime_data: AnimeUpdate,
    anime_service: AnimeService = Depends(get_anime_service),
    current_user: User = Depends(get_current_user),
):
    """Update an anime. Requires content_manager or super_admin."""
    anime = await anime_service.update_anime(_anime_id(anime_id), anime_data.model_dump(exclude_unset=True), actor_id=current_user.id, client_addr=RateLimitMiddleware._client_ip(request))
    if not anime:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Anime not found")
    return AnimeResponse.model_validate(anime)


@router.delete(
    "/{anime_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role("super_admin"))],
    responses={400: {"model": HTTPErrorResponse}, 403: {"model": HTTPErrorResponse}, 404: {"model": HTTPErrorResponse}},
)
async def delete_anime(
    request: Request,
    anime_id: str,
    anime_service: AnimeService = Depends(get_anime_service),
    current_user: User = Depends(get_current_user),
):
    """Delete an anime. Requires super_admin."""
    deleted = await anime_service.delete_anime(_anime_id(anime_id), actor_id=current_user.id, client_addr=RateLimitMiddleware._client_ip(request))
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Anime not found")
    return None


@router.get(
    "/{anime_id}/episodes",
    response_model=List[EpisodePublicResponse],
    responses={400: {"model": HTTPErrorResponse}, 404: {"model": HTTPErrorResponse}},
)
async def get_anime_episodes(
    request: Request,
    anime_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    anime_service: AnimeService = Depends(get_anime_service),
):
    """Get public episode metadata for an anime without media URLs."""
    if _is_bait_anime_identifier(anime_id):
        await _record_bait_anime_access(request, anime_service.anime_repo.session, anime_id, "anime_episodes")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Anime not found")
    episodes = await anime_service.get_episodes_by_anime(_anime_id(anime_id), skip=skip, limit=limit)
    return [EpisodePublicResponse.model_validate(episode) for episode in episodes]
