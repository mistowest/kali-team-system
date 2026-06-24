"""
User controller handling user-related HTTP endpoints.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.services.user_service import UserService
from app.repo.user_repo import UserRepository
from app.repo.audit_repo import AuditRepository
from app.models.schemas.user_schemas import (
    UserBase,
    UserCreate,
    UserUpdate,
    UserResponse
)
from app.security.dependencies import get_current_user, require_role
from app.models.user_model import User
from app.models.schemas.auth_schemas import HTTPErrorResponse


router = APIRouter()


def get_user_service(
    session: AsyncSession = Depends(get_db_session)
) -> UserService:
    """
    Dependency to get user service instance.

    Args:
        session: Database session

    Returns:
        UserService: User service instance
    """
    user_repo = UserRepository(session)
    audit_repo = AuditRepository(session)
    return UserService(user_repo=user_repo, audit_repo=audit_repo)


@router.get(
    "/me",
    response_model=UserResponse,
    responses={
        401: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def get_current_user_info(
    user_service: UserService = Depends(get_user_service),
    current_user: User = Depends(get_current_user)
):
    """
    Get current user's information.

    Args:
        current_user: Current authenticated user

    Returns:
        UserResponse: Current user data
    """
    try:
        user = await user_service.get_user(current_user.id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        return UserResponse.from_orm(user)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get(
    "/me/history",
    response_model=List[dict],  # Would use proper history response model
    responses={
        401: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def get_user_history(
    user_service: UserService = Depends(get_user_service),
    current_user: User = Depends(get_current_user)
):
    """
    Get current user's watching history.

    Args:
        current_user: Current authenticated user

    Returns:
        List[dict]: List of history entries
    """
    # Placeholder implementation
    return []


@router.get(
    "/",
    response_model=List[UserResponse],
    dependencies=[Depends(require_role(["super_admin"]))],
    responses={
        403: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def get_users(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    tipo_plano: Optional[str] = Query(None, description="Filter by subscription plan"),
    user_service: UserService = Depends(get_user_service)
):
    """
    Get multiple users with optional filtering and pagination.

    Requires super_admin role.

    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return
        tipo_plano: Optional subscription plan filter

    Returns:
        List[UserResponse]: List of users
    """
    try:
        if tipo_plano:
            users = await user_service.get_users_by_plan(tipo_plano, skip=skip, limit=limit)
        else:
            users = await user_service.get_users(skip=skip, limit=limit)
        return [UserResponse.from_orm(user) for user in users]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.put(
    "/me/plan",
    response_model=UserResponse,
    dependencies=[Depends(require_role(["super_admin"]))],
    responses={
        400: {"model": HTTPErrorResponse},
        403: {"model": HTTPErrorResponse},
        404: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def update_user_plan(
    user_id: str,
    novo_plano: str,
    user_service: UserService = Depends(get_user_service),
    current_user: User = Depends(get_current_user)
):
    """
    Update user's subscription plan.

    Requires super_admin role.

    Args:
        user_id: User ID to update
        novo_plano: New subscription plan (free or premium)

    Returns:
        UserResponse: Updated user data
    """
    try:
        user = await user_service.update_user_plan(user_id, novo_plano)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        return UserResponse.from_orm(user)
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


@router.put(
    "/me/role",
    response_model=UserResponse,
    dependencies=[Depends(require_role(["super_admin"]))],
    responses={
        400: {"model": HTTPErrorResponse},
        403: {"model": HTTPErrorResponse},
        404: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def update_user_role(
    user_id: str,
    role_id: str,
    user_service: UserService = Depends(get_user_service),
    current_user: User = Depends(get_current_user)
):
    """
    Update user's role.

    Requires super_admin role.

    Args:
        user_id: User ID to update
        role_id: New role ID

    Returns:
        UserResponse: Updated user data
    """
    try:
        user = await user_service.update_user_role(user_id, role_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        return UserResponse.from_orm(user)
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