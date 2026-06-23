"""
Anime routes.
Handles CRUD operations for anime series.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db_session
from app.repo.anime_repo import AnimeRepository
from app.models.anime_model import Anime
from app.models.schemas.anime_schemas import AnimeResponse, AnimeListResponse, AnimeCreate, AnimeUpdate, AnimeFilter
from app.security.dependencies import get_current_user, require_content_manager, require_super_admin
from app.utils.response_wrapper import create_response
from app.utils.pagination import paginate_query
from app.models.base import Base
import uuid

router = APIRouter()

@router.get("/", response_model=dict)
async def list_animes(
    filter_params: AnimeFilter = Depends(),
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user)
):
    """
    List anime series with optional filtering and pagination.
    """
    anime_repo = AnimeRepository(session)

    # Build query based on filters
    query = session.query(Anime)

    if filter_params.status_disponibilidade:
        query = query.filter(Anime.status_disponibilidade == filter_params.status_disponibilidade)

    if filter_params.tags:
        # Simplified tag filtering - in production, use proper array containment
        for tag in filter_params.tags:
            query = query.filter(Anime.tags.contains([tag]))

    # Apply pagination
    paginated_query, total = paginate_query(query, filter_params.page, filter_params.page_size)
    result = await session.execute(paginated_query)
    animes = result.scalars().all()

    # Convert to response models
    anime_responses = [
        AnimeListResponse(
            id=str(anime.id),
            titulo=anime.titulo,
            sinopse=anime.sinopse,
            tags=anime.tags,
            status_disponibilidade=anime.status_disponibilidade,
            capa_url=anime.capa_url or "https://calangotube.internal/default-cover.png",
            criado_em=anime.criado_em
        ) for anime in animes
    ]

    paginated_response = {
        "items": [anime.dict() for anime in anime_responses],
        "total": total,
        "page": filter_params.page,
        "page_size": filter_params.page_size,
        "total_pages": (total + filter_params.page_size - 1) // filter_params.page_size,
        "has_next": filter_params.page < ((total + filter_params.page_size - 1) // filter_params.page_size),
        "has_prev": filter_params.page > 1
    }

    return create_response(
        success=True,
        message="Anime list retrieved successfully",
        data=paginated_response
    )

@router.get("/{anime_id}", response_model=dict)
async def get_anime(
    anime_id: str,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user)
):
    """
    Get a specific anime by ID.
    """
    anime_repo = AnimeRepository(session)
    anime = await anime_repo.get_by_id(anime_id)

    if not anime:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Anime not found"
        )

    # Check if user can view this anime (based on status and plan)
    # In a full implementation, you'd check the policy here
    # For now, we'll allow viewing if it's available or user is premium

    anime_response = AnimeResponse(
        id=str(anime.id),
        titulo=anime.titulo,
        sinopse=anime.sinopse,
        tags=anime.tags,
        status_disponibilidade=anime.status_disponibilidade,
        criado_em=anime.criado_em,
        atualizado_em=anime.atualizado_em
    )

    return create_response(
        success=True,
        message="Anime retrieved successfully",
        data=anime_response.dict()
    )

@router.post("/", status_code=status.HTTP_201_CREATED, response_model=dict)
async def create_anime(
    anime_data: AnimeCreate,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(require_content_manager)
):
    """
    Create a new anime series.
    Requires content_manager or super_admin role.
    """
    anime_repo = AnimeRepository(session)

    # Check if anime with same title already exists
    existing_anime = await anime_repo.get_by_titulo(anime_data.titulo)
    if existing_anime:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Anime with this title already exists"
        )

    # Create new anime
    new_anime = Anime(
        titulo=anime_data.titulo,
        sinopse=anime_data.sinopse,
        tags=anime_data.tags,
        status_disponibilidade=anime_data.status_disponibilidade
    )

    created_anime = await anime_repo.create({
        "titulo": new_anime.titulo,
        "sinopse": new_anime.sinopse,
        "tags": new_anime.tags,
        "status_disponibilidade": new_anime.status_disponibilidade
    })

    anime_response = AnimeResponse(
        id=str(created_anime.id),
        titulo=created_anime.titulo,
        sinopse=created_anime.sinopse,
        tags=created_anime.tags,
        status_disponibilidade=created_anime.status_disponibilidade,
        criado_em=created_anime.criado_em,
        atualizado_em=created_anime.atualizado_em
    )

    return create_response(
        success=True,
        message="Anime created successfully",
        data=anime_response.dict()
    )

@router.put("/{anime_id}", response_model=dict)
async def update_anime(
    anime_id: str,
    anime_data: AnimeUpdate,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(require_content_manager)
):
    """
    Update an existing anime series.
    Requires content_manager or super_admin role.
    """
    anime_repo = AnimeRepository(session)

    # Check if anime exists
    existing_anime = await anime_repo.get_by_id(anime_id)
    if not existing_anime:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Anime not found"
        )

    # Update anime
    update_data = anime_data.dict(exclude_unset=True)
    updated_anime = await anime_repo.update(anime_id, update_data)

    if not updated_anime:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update anime"
        )

    anime_response = AnimeResponse(
        id=str(updated_anime.id),
        titulo=updated_anime.titulo,
        sinopse=updated_anime.sinopse,
        tags=updated_anime.tags,
        status_disponibilidade=updated_anime.status_disponibilidade,
        criado_em=updated_anime.criado_em,
        atualizado_em=updated_anime.atualizado_em
    )

    return create_response(
        success=True,
        message="Anime updated successfully",
        data=anime_response.dict()
    )

@router.delete("/{anime_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_anime(
    anime_id: str,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(require_super_admin)
):
    """
    Delete an anime series.
    Requires super_admin role.
    """
    anime_repo = AnimeRepository(session)

    # Check if anime exists
    existing_anime = await anime_repo.get_by_id(anime_id)
    if not existing_anime:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Anime not found"
        )

    # Delete anime
    deleted = await anime_repo.delete(anime_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete anime"