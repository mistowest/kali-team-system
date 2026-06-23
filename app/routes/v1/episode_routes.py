"""
Episode routes.
Handles operations for anime episodes.
"""

import time
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db_session
from app.repo.episode_repo import EpisodeRepository
from app.models.episode_model import Episode
from app.models.schemas.episode_schemas import EpisodeResponse, EpisodeListResponse, EpisodeCreate, EpisodeUpdate, WatchResponse, EpisodeFilter
from app.security.dependencies import get_current_user, require_content_manager, require_super_admin, require_free_or_premium
from app.utils.response_wrapper import create_response
from app.utils.pagination import paginate_query
import uuid

router = APIRouter()

@router.get("/", response_model=dict)
async def list_episodes(
    filter_params: EpisodeFilter = Depends(),
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user)
):
    """
    List episodes with optional filtering and pagination.
    Note: In a real API, this would likely be nested under /animes/{anime_id}/episodes
    """
    episode_repo = EpisodeRepository(session)

    # Start with base query
    query = session.query(Episode)

    # Filter by premium_only if specified
    if filter_params.premium_only is not None:
        query = query.filter(Episode.premium_only == filter_params.premium_only)

    # Apply pagination
    paginated_query, total = paginate_query(query, filter_params.page, filter_params.page_size)
    result = await session.execute(paginated_query)
    episodes = result.scalars().all()

    # Convert to response models
    episode_responses = [
        EpisodeListResponse(
            id=str(episode.id),
            numero=episode.numero,
            thumbnail_url=episode.thumbnail_url,
            premium_only=episode.premium_only
        ) for episode in episodes
    ]

    paginated_response = {
        "items": [episode.dict() for episode in episode_responses],
        "total": total,
        "page": filter_params.page,
        "page_size": filter_params.page_size,
        "total_pages": (total + filter_params.page_size - 1) // filter_params.page_size,
        "has_next": filter_params.page < ((total + filter_params.page_size - 1) // filter_params.page_size),
        "has_prev": filter_params.page > 1
    }

    return create_response(
        success=True,
        message="Episode list retrieved successfully",
        data=paginated_response
    )

@router.get("/{episode_id}", response_model=dict)
async def get_episode(
    episode_id: str,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user)
):
    """
    Get a specific episode by ID.
    """
    episode_repo = EpisodeRepository(session)
    episode = await episode_repo.get_by_id(episode_id)

    if not episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Episode not found"
        )

    episode_response = EpisodeResponse(
        id=str(episode.id),
        numero=episode.numero,
        thumbnail_url=episode.thumbnail_url,
        premium_only=episode.premium_only,
        criado_em=episode.criado_em
    )

    return create_response(
        success=True,
        message="Episode retrieved successfully",
        data=episode_response.dict()
    )

@router.post("/", status_code=status.HTTP_201_CREATED, response_model=dict)
async def create_episode(
    episode_data: EpisodeCreate,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(require_content_manager)
):
    """
    Create a new episode.
    Requires content_manager or super_admin role.
    Note: In a real implementation, this would require anime_id in the path or body
    """
    episode_repo = EpisodeRepository(session)

    # In a real implementation, you'd validate that the anime exists
    # and that the episode number doesn't already exist for that anime

    # For this example, we'll create a simplified episode
    new_episode = Episode(
        anime_id=uuid.uuid4(),  # Would be actual anime ID
        numero=episode_data.numero,
        url_midia_protegida="https://storage.example.com/media.mp4",  # Would be set by media upload service
        thumbnail_url=episode_data.thumbnail_url,
        premium_only=episode_data.premium_only
    )

    created_episode = await episode_repo.create({
        "anime_id": str(new_episode.anime_id),
        "numero": new_episode.numero,
        "url_midia_protegida": new_episode.url_midia_protegida,
        "thumbnail_url": new_episode.thumbnail_url,
        "premium_only": new_episode.premium_only
    })

    episode_response = EpisodeResponse(
        id=str(created_episode.id),
        numero=created_episode.numero,
        thumbnail_url=created_episode.thumbnail_url,
        premium_only=created_episode.premium_only,
        criado_em=created_episode.criado_em
    )

    return create_response(
        success=True,
        message="Episode created successfully",
        data=episode_response.dict()
    )

@router.put("/{episode_id}", response_model=dict)
async def update_episode(
    episode_id: str,
    episode_data: EpisodeUpdate,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(require_content_manager)
):
    """
    Update an existing episode.
    Requires content_manager or super_admin role.
    """
    episode_repo = EpisodeRepository(session)

    # Check if episode exists
    existing_episode = await episode_repo.get_by_id(episode_id)
    if not existing_episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Episode not found"
        )

    # Update episode
    update_data = episode_data.dict(exclude_unset=True)
    updated_episode = await episode_repo.update(episode_id, update_data)

    if not updated_episode:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update episode"
        )

    episode_response = EpisodeResponse(
        id=str(updated_episode.id),
        numero=updated_episode.numero,
        thumbnail_url=updated_episode.thumbnail_url,
        premium_only=updated_episode.premium_only,
        criado_em=updated_episode.criado_em
    )

    return create_response(
        success=True,
        message="Episode updated successfully",
        data=episode_response.dict()
    )

@router.delete("/{episode_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_episode(
    episode_id: str,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(require_super_admin)
):
    """
    Delete an episode.
    Requires super_admin role.
    """
    episode_repo = EpisodeRepository(session)

    # Check if episode exists
    existing_episode = await episode_repo.get_by_id(episode_id)
    if not existing_episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Episode not found"
        )

    # Delete episode
    deleted = await episode_repo.delete(episode_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete episode"
        )

    return None  # 204 No Content

@router.get("/{episode_id}/watch", response_model=dict)
async def watch_episode(
    episode_id: str,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(require_free_or_premium)
):
    """
    Get a signed URL for watching an episode.
    Checks user's plan vs episode's premium_only status.
    """
    episode_repo = EpisodeRepository(session)
    episode = await episode_repo.get_by_id(episode_id)

    if not episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Episode not found"
        )

    # Check if user can watch this episode (policy check)
    # In a full implementation, you'd use EpisodePolicy.can_watch(current_user, episode)
    # For this example, we'll do a simplified check
    if episode.premium_only and current_user.tipo_plano != "premium":
        # Check if user is admin or content manager (who can watch anything)
        if current_user.role not in ["super_admin", "content_manager"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Premium subscription required to watch this episode"
            )

    # In a real implementation, you would:
    # 1. Verify the user has permission to watch (done above)
    # 2. Generate a signed URL for the media
    # 3. Return the signed URL with expiration

    # For this example, we'll return a mock signed URL
    signed_url = f"https://storage.example.com/media/{episode_id}.mp4?token=mock_token&expires={int(time.time()) + 3600}"

    watch_response = WatchResponse(
        signed_url=signed_url,
        expires_in=3600  # 1 hour
    )

    return create_response(
        success=True,
        message="Signed URL generated successfully",
        data=watch_response.dict()
    )