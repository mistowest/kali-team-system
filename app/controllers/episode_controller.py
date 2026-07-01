"""
Episode controller handling episode-related HTTP endpoints.
"""
from __future__ import annotations

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.middleware.rate_limit_middleware import RateLimitMiddleware
from app.models.schemas.auth_schemas import HTTPErrorResponse
from app.models.schemas.episode_schemas import (
    EpisodeAdminResponse,
    EpisodeCreate,
    EpisodePublicResponse,
    EpisodeUpdate,
    EpisodeWatchResponse,
)
from app.models.user_model import User
from app.repo.audit_repo import AuditRepository
from app.repo.episode_repo import EpisodeRepository
from app.security.dependencies import get_current_user, get_user_role_name, require_plan, require_role
from app.services.episode_service import EpisodeService
from app.services.media_storage_service import MediaStorageService
from app.utils.validators import validate_uuid


router = APIRouter()


def get_episode_service(session: AsyncSession = Depends(get_db_session)) -> EpisodeService:
    episode_repo = EpisodeRepository(session)
    audit_repo = AuditRepository(session)
    return EpisodeService(
        episode_repo=episode_repo,
        audit_repo=audit_repo,
        media_storage_service=MediaStorageService(),
    )


def _episode_id(value: str) -> UUID:
    try:
        return validate_uuid(value)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid episode ID") from exc


@router.get(
    "/free",
    response_model=List[EpisodePublicResponse],
    responses={500: {"model": HTTPErrorResponse}},
)
async def get_free_episodes(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    episode_service: EpisodeService = Depends(get_episode_service),
):
    """Get episodes that do not require premium subscription."""
    episodes = await episode_service.get_free_episodes(skip=skip, limit=limit)
    return [EpisodePublicResponse.model_validate(episode) for episode in episodes]


@router.get(
    "/premium",
    response_model=List[EpisodePublicResponse],
    dependencies=[Depends(require_plan("premium"))],
    responses={403: {"model": HTTPErrorResponse}, 500: {"model": HTTPErrorResponse}},
)
async def get_premium_episodes(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    episode_service: EpisodeService = Depends(get_episode_service),
):
    """Get premium episodes. Protected media URLs remain hidden."""
    episodes = await episode_service.get_premium_episodes(skip=skip, limit=limit)
    return [EpisodePublicResponse.model_validate(episode) for episode in episodes]


@router.post(
    "/",
    response_model=EpisodeAdminResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role("content_manager", "super_admin"))],
    responses={400: {"model": HTTPErrorResponse}, 403: {"model": HTTPErrorResponse}, 500: {"model": HTTPErrorResponse}},
)
async def create_episode(
    request: Request,
    episode_data: EpisodeCreate,
    episode_service: EpisodeService = Depends(get_episode_service),
    current_user: User = Depends(get_current_user),
):
    """Create an episode. Requires content_manager or super_admin."""
    try:
        episode = await episode_service.create_episode(episode_data.model_dump(), actor_id=current_user.id, client_addr=RateLimitMiddleware._client_ip(request))
        return EpisodeAdminResponse.model_validate(episode)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid episode payload") from exc


@router.get(
    "/",
    response_model=List[EpisodePublicResponse],
    responses={500: {"model": HTTPErrorResponse}},
)
async def get_episodes(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    episode_service: EpisodeService = Depends(get_episode_service),
):
    """Get episodes without exposing internal media references."""
    episodes = await episode_service.get_episodes(skip=skip, limit=limit)
    return [EpisodePublicResponse.model_validate(episode) for episode in episodes]


@router.get(
    "/{episode_id}",
    response_model=EpisodePublicResponse,
    responses={400: {"model": HTTPErrorResponse}, 404: {"model": HTTPErrorResponse}, 500: {"model": HTTPErrorResponse}},
)
async def get_episode(
    episode_id: str,
    episode_service: EpisodeService = Depends(get_episode_service),
):
    """Get one episode without exposing its protected media reference."""
    episode = await episode_service.get_episode(_episode_id(episode_id))
    if not episode:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Episode not found")
    return EpisodePublicResponse.model_validate(episode)


@router.put(
    "/{episode_id}",
    response_model=EpisodeAdminResponse,
    dependencies=[Depends(require_role("content_manager", "super_admin"))],
    responses={400: {"model": HTTPErrorResponse}, 403: {"model": HTTPErrorResponse}, 404: {"model": HTTPErrorResponse}},
)
async def update_episode(
    request: Request,
    episode_id: str,
    episode_data: EpisodeUpdate,
    episode_service: EpisodeService = Depends(get_episode_service),
    current_user: User = Depends(get_current_user),
):
    """Update an episode. Requires content_manager or super_admin."""
    try:
        episode = await episode_service.update_episode(_episode_id(episode_id), episode_data.model_dump(exclude_unset=True), actor_id=current_user.id, client_addr=RateLimitMiddleware._client_ip(request))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid episode payload") from exc
    if not episode:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Episode not found")
    return EpisodeAdminResponse.model_validate(episode)


@router.delete(
    "/{episode_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role("super_admin"))],
    responses={400: {"model": HTTPErrorResponse}, 403: {"model": HTTPErrorResponse}, 404: {"model": HTTPErrorResponse}},
)
async def delete_episode(
    request: Request,
    episode_id: str,
    episode_service: EpisodeService = Depends(get_episode_service),
    current_user: User = Depends(get_current_user),
):
    """Delete an episode. Requires super_admin."""
    deleted = await episode_service.delete_episode(_episode_id(episode_id), actor_id=current_user.id, client_addr=RateLimitMiddleware._client_ip(request))
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Episode not found")
    return None


@router.get(
    "/{episode_id}/watch",
    response_model=EpisodeWatchResponse,
    responses={400: {"model": HTTPErrorResponse}, 404: {"model": HTTPErrorResponse}},
)
async def watch_episode(
    request: Request,
    episode_id: str,
    episode_service: EpisodeService = Depends(get_episode_service),
    current_user: User = Depends(get_current_user),
):
    """Return a same-origin stream endpoint when the current user can watch the episode."""
    try:
        watch_data = await episode_service.get_watch_url(
            episode_id=_episode_id(episode_id),
            user_id=current_user.id,
            user_tipo_plano=current_user.tipo_plano,
            user_role=get_user_role_name(current_user),
            plan_expires_at=current_user.plan_expires_at,
            client_addr=RateLimitMiddleware._client_ip(request),
        )
        return EpisodeWatchResponse(
            stream_url=watch_data["stream_url"],
            expires_in=watch_data["expires_in"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Episode not found") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Episode not found") from exc
