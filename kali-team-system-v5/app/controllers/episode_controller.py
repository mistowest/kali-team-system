"""
Episode controller handling episode-related HTTP endpoints.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.services.episode_service import EpisodeService
from app.repo.episode_repo import EpisodeRepository
from app.repo.audit_repo import AuditRepository
from app.models.schemas.episode_schemas import (
    EpisodeCreate,
    EpisodeUpdate,
    EpisodeResponse,
    EpisodeWatchResponse
)
from app.security.dependencies import get_current_user, require_role, require_plan
from app.models.user_model import User
from app.models.schemas.auth_schemas import HTTPErrorResponse
from app.services.media_storage_service import MediaStorageService


router = APIRouter()


def get_episode_service(
    session: AsyncSession = Depends(get_db_session)
) -> EpisodeService:
    """
    Dependency to get episode service instance.

    Args:
        session: Database session

    Returns:
        EpisodeService: Episode service instance
    """
    episode_repo = EpisodeRepository(session)
    audit_repo = AuditRepository(session)
    # In real implementation, we would inject MediaStorageService
    # For now, using None as placeholder
    media_storage_service = MediaStorageService()
    return EpisodeService(
        episode_repo=episode_repo,
        audit_repo=audit_repo,
        media_storage_service=media_storage_service
    )


@router.post(
    "/",
    response_model=EpisodeResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role(["content_manager", "super_admin"]))],
    responses={
        400: {"model": HTTPErrorResponse},
        403: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def create_episode(
    episode_data: EpisodeCreate,
    episode_service: EpisodeService = Depends(get_episode_service),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new episode.

    Requires content_manager or super_admin role.

    Args:
        episode_data: Episode creation data

    Returns:
        EpisodeResponse: Created episode data
    """
    try:
        episode = await episode_service.create_episode(episode_data.dict())
        return EpisodeResponse.from_orm(episode)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get(
    "/",
    response_model=List[EpisodeResponse],
    responses={
        500: {"model": HTTPErrorResponse}
    }
)
async def get_episodes(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    episode_service: EpisodeService = Depends(get_episode_service)
):
    """
    Get multiple episodes with pagination.

    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return

    Returns:
        List[EpisodeResponse]: List of episodes
    """
    try:
        episodes = await episode_service.get_episodes(skip=skip, limit=limit)
        return [EpisodeResponse.from_orm(episode) for episode in episodes]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get(
    "/{episode_id}",
    response_model=EpisodeResponse,
    responses={
        404: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def get_episode(
    episode_id: str,
    episode_service: EpisodeService = Depends(get_episode_service)
):
    """
    Get episode by ID.

    Args:
        episode_id: Episode ID

    Returns:
        EpisodeResponse: Episode data
    """
    try:
        episode = await episode_service.get_episode(episode_id)
        if not episode:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Episode not found"
            )
        return EpisodeResponse.from_orm(episode)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid episode ID"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.put(
    "/{episode_id}",
    response_model=EpisodeResponse,
    dependencies=[Depends(require_role(["content_manager", "super_admin"]))],
    responses={
        400: {"model": HTTPErrorResponse},
        403: {"model": HTTPErrorResponse},
        404: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def update_episode(
    episode_id: str,
    episode_data: EpisodeUpdate,
    episode_service: EpisodeService = Depends(get_episode_service),
    current_user: User = Depends(get_current_user)
):
    """
    Update an existing episode.

    Requires content_manager or super_admin role.

    Args:
        episode_id: Episode ID
        episode_data: Episode update data

    Returns:
        EpisodeResponse: Updated episode data
    """
    try:
        episode = await episode_service.update_episode(episode_id, episode_data.dict(exclude_unset=True))
        if not episode:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Episode not found"
            )
        return EpisodeResponse.from_orm(episode)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.delete(
    "/{episode_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role(["super_admin"]))],
    responses={
        403: {"model": HTTPErrorResponse},
        404: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def delete_episode(
    episode_id: str,
    episode_service: EpisodeService = Depends(get_episode_service),
    current_user: User = Depends(get_current_user)
):
    """
    Delete an episode.

    Requires super_admin role.

    Args:
        episode_id: Episode ID

    Returns:
        None: 204 No Content on success
    """
    try:
        deleted = await episode_service.delete_episode(episode_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Episode not found"
            )
        return None
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get(
    "/{episode_id}/watch",
    response_model=EpisodeWatchResponse,
    responses={
        403: {"model": HTTPErrorResponse},
        404: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def watch_episode(
    episode_id: str,
    episode_service: EpisodeService = Depends(get_episode_service),
    current_user: User = Depends(get_current_user)
):
    """
    Get a signed URL for watching an episode.

    Checks user's subscription plan against episode's premium_only flag.
    Returns a temporary signed URL for media access.

    Args:
        episode_id: Episode ID
        current_user: Current authenticated user

    Returns:
        EpisodeWatchResponse: Signed URL and expiration time
    """
    try:
        signed_url_data = await episode_service.get_watch_url(
            episode_id=episode_id,
            user_id=current_user.id,
            user_tipo_plano=current_user.tipo_plano
        )
        return EpisodeWatchResponse(
            signed_url=signed_url_data["signed_url"],
            expires_in=signed_url_data["expires_in"]
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get(
    "/free",
    response_model=List[dict],  # Would use EpisodeResponse in real implementation
    responses={
        500: {"model": HTTPErrorResponse}
    }
)
async def get_free_episodes(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    episode_service: EpisodeService = Depends(get_episode_service)
):
    """
    Get free episodes (episodes that don't require premium subscription).

    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return

    Returns:
        List[dict]: List of free episode data
    """
    try:
        # In real implementation, we would use proper response model
        episodes = await episode_service.get_free_episodes(skip=skip, limit=limit)
        return [
            {
                "id": str(episode.id),
                "anime_id": str(episode.anime_id),
                "numero": episode.numero,
                "premium_only": episode.premium_only,
                # url_midia_protegida is intentionally omitted for security
            }
            for episode in episodes
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get(
    "/premium",
    response_model=List[dict],  # Would use EpisodeResponse in real implementation
    dependencies=[Depends(require_plan("premium"))],
    responses={
        403: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def get_premium_episodes(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    episode_service: EpisodeService = Depends(get_episode_service)
):
    """
    Get premium episodes (episodes that require premium subscription).

    Requires premium subscription plan.

    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return

    Returns:
        List[dict]: List of premium episode data
    """
    try:
        # In real implementation, we would use proper response model
        episodes = await episode_service.get_premium_episodes(skip=skip, limit=limit)
        return [
            {
                "id": str(episode.id),
                "anime_id": str(episode.anime_id),
                "numero": episode.numero,
                "premium_only": episode.premium_only,
                # url_midia_protegida is intentionally omitted for security
            }
            for episode in episodes
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )