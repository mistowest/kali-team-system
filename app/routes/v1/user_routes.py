"""
User routes.
Handles user profile, history, and admin user management.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db_session
from app.repo.user_repo import UserRepository
from app.models.user_model import User
from app.models.schemas.user_schemas import UserResponse, UserProfile, UserHistoryItem, UserHistoryResponse, UserUpdateRequest, UserCreateAdmin, UserUpdateAdmin
from app.security.dependencies import get_current_user, require_super_admin
from app.utils.response_wrapper import create_response
from datetime import datetime
import uuid

router = APIRouter()

@router.get("/me", response_model=dict)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current user's information.
    """
    user_profile = UserProfile(
        id=str(current_user.id),
        email="user@example.com",  # Would be actual email in real implementation
        tipo_plano=current_user.tipo_plano,
        role="user_role",  # Would be actual role name
        criado_em=current_user.criado_em,
        atualizado_em=current_user.atualizado_em
    )

    return create_response(
        success=True,
        message="User information retrieved successfully",
        data=user_profile.dict()
    )

@router.get("/me/history", response_model=dict)
async def get_user_history(
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user)
):
    """
    Get current user's watch history.
    """
    # In a real implementation, you'd use the history repository
    # For now, we'll return mock data

    history_items = [
        UserHistoryItem(
            episodio_id="episode_id_1",
            anime_titulo="Sample Anime",
            episodio_numero=1,
            tempo_parada=120,
            atualizado_em=datetime.now()
        )
    ]

    history_response = UserHistoryResponse(
        historico=history_items,
        total=len(history_items),
        page=1,
        page_size=20
    )

    return create_response(
        success=True,
        message="User history retrieved successfully",
        data=history_response.dict()
    )

# Admin endpoints for user management
@router.get("/", response_model=dict)
async def list_users(
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(require_super_admin)
):
    """
    List all users.
    Requires super_admin role.
    """
    # In a real implementation, you'd use the user repository
    # For now, we'll return mock data

    users = [
        UserResponse(
            id="user_id_1",
            email="user1@example.com",
            tipo_plano="premium",
            role="premium_user",
            criado_em=datetime.now()
        )
    ]

    return create_response(
        success=True,
        message="Users retrieved successfully",
        data=[user.dict() for user in users]
    )

@router.post("/", status_code=status.HTTP_201_CREATED, response_model=dict)
async def create_user(
    user_data: UserCreateAdmin,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(require_super_admin)
):
    """
    Create a new user.
    Requires super_admin role.
    """
    # In a real implementation, you'd:
    # 1. Hash the email and password
    # 2. Get the role ID
    # 3. Create the user in database
    # For now, we'll return mock data

    new_user = UserResponse(
        id="new_user_id",
        email=user_data.email,
        tipo_plano=user_data.tipo_plano,
        role=user_data.role,
        criado_em=datetime.now()
    )

    return create_response(
        success=True,
        message="User created successfully",
        data=new_user.dict()
    )

@router.put("/{user_id}", response_model=dict)
async def update_user(
    user_id: str,
    user_data: UserUpdateAdmin,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(require_super_admin)
):
    """
    Update an existing user.
    Requires super_admin role.
    """
    # In a real implementation, you'd update the user in database
    # For now, we'll return mock data

    updated_user = UserResponse(
        id=user_id,
        email="updated@example.com",
        tipo_plano="premium",
        role="premium_user",
        criado_em=datetime.now(),
        atualizado_em=datetime.now()
    )

    return create_response(
        success=True,
        message="User updated successfully",
        data=updated_user.dict()
    )

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: str,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(require_super_admin)
):
    """
    Delete a user.
    Requires super_admin role.
    """
    # In a real implementation, you'd delete the user from database
    # For now, we'll just return success

    return None  # 204 No Content