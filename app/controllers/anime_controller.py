"""
Anime controller handling anime-related HTTP endpoints.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.services.anime_service import AnimeService
from app.repo.anime_repo import AnimeRepository
from app.repo.audit_repo import AuditRepository
from app.models.schemas.anime_schemas import (
    AnimeCreate,
    AnimeUpdate,
    AnimeResponse
)
from app.models.schemas.auth_schemas import HTTPErrorResponse
from app.security.dependencies import get_current_user, require_role
from app.models.user_model import User


router = APIRouter()


def get_anime_service(
    session: AsyncSession = Depends(get_db_session)
) -> AnimeService:
    """
    Dependency to get anime service instance.

    Args:
        session: Database session

    Returns:
        AnimeService: Anime service instance
    """
    anime_repo = AnimeRepository(session)
    audit_repo = AuditRepository(session)
    return AnimeService(anime_repo=anime_repo, audit_repo=audit_repo)


@router.post(
    "/",
    response_model=AnimeResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role(["content_manager", "super_admin"]))],
    responses={
        400: {"model": HTTPErrorResponse},
        403: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def create_anime(
    anime_data: AnimeCreate,
    anime_service: AnimeService = Depends(get_anime_service),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new anime.

    Requires content_manager or super_admin role.

    Args:
        anime_data: Anime creation data

    Returns:
        AnimeResponse: Created anime data
    """
    try:
        anime = await anime_service.create_anime(anime_data.dict())
        return AnimeResponse.from_orm(anime)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get(
    "/",
    response_model=List[AnimeResponse],
    responses={
        500: {"model": HTTPErrorResponse}
    }
)
async def get_animes(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    status: Optional[str] = Query(None, description="Filter by availability status"),
    anime_service: AnimeService = Depends(get_anime_service)
):
    """
    Get multiple anime with optional filtering and pagination.

    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return
        status: Optional status filter (available, coming_soon, unavailable)

    Returns:
        List[AnimeResponse]: List of anime
    """
    try:
        animes = await anime_service.get_animes(
            skip=skip, limit=limit, status=status
        )
        return [AnimeResponse.from_orm(anime) for anime in animes]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get(
    "/{anime_id}",
    response_model=AnimeResponse,
    responses={
        404: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def get_anime(
    anime_id: str,
    anime_service: AnimeService = Depends(get_anime_service)
):
    """
    Get anime by ID.

    Args:
        anime_id: Anime ID

    Returns:
        AnimeResponse: Anime data
    """
    try:
        anime = await anime_service.get_anime(anime_id)
        if not anime:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Anime not found"
            )
        return AnimeResponse.from_orm(anime)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid anime ID"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.put(
    "/{anime_id}",
    response_model=AnimeResponse,
    dependencies=[Depends(require_role(["content_manager", "super_admin"]))],
    responses={
        400: {"model": HTTPErrorResponse},
        403: {"model": HTTPErrorResponse},
        404: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def update_anime(
    anime_id: str,
    anime_data: AnimeUpdate,
    anime_service: AnimeService = Depends(get_anime_service),
    current_user: User = Depends(get_current_user)
):
    """
    Update an existing anime.

    Requires content_manager or super_admin role.

    Args:
        anime_id: Anime ID
        anime_data: Anime update data

    Returns:
        AnimeResponse: Updated anime data
    """
    try:
        anime = await anime_service.update_anime(anime_id, anime_data.dict(exclude_unset=True))
        if not anime:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Anime not found"
            )
        return AnimeResponse.from_orm(anime)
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
    "/{anime_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role(["super_admin"]))],
    responses={
        403: {"model": HTTPErrorResponse},
        404: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def delete_anime(
    anime_id: str,
    anime_service: AnimeService = Depends(get_anime_service),
    current_user: User = Depends(get_current_user)
):
    """
    Delete an anime.

    Requires super_admin role.

    Args:
        anime_id: Anime ID

    Returns:
        None: 204 No Content on success
    """
    try:
        deleted = await anime_service.delete_anime(anime_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Anime not found"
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
    "/{anime_id}/episodes",
    response_model=List[dict],  # Would use EpisodeResponse in real implementation
    responses={
        404: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def get_anime_episodes(
    anime_id: str,
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    anime_service: AnimeService = Depends(get_anime_service)
):
    """
    Get episodes for a specific anime.

    Args:
        anime_id: Anime ID
        skip: Number of records to skip
        limit: Maximum number of records to return

    Returns:
        List[dict]: List of episode data
    """
    try:
        # In real implementation, we would convert anime_id to UUID and use proper response model
        # For now, returning placeholder structure
        episodes = await anime_service.get_episodes_by_anime(anime_id, skip=skip, limit=limit)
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
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid anime ID"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )