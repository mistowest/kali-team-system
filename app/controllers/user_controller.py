"""
User controller handling user-related HTTP endpoints.
"""
from __future__ import annotations

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.models.schemas.auth_schemas import HTTPErrorResponse
from app.models.schemas.user_schemas import UserPlanUpdate, UserResponse, UserRoleUpdate, UserStatusUpdate
from app.models.user_model import User
from app.repo.audit_repo import AuditRepository
from app.repo.user_repo import UserRepository
from app.security.cookies import clear_auth_cookies
from app.security.dependencies import get_current_user, require_recent_auth, require_role
from app.services.user_service import UserService
from app.utils.validators import validate_plan, validate_uuid


router = APIRouter()


def get_user_service(session: AsyncSession = Depends(get_db_session)) -> UserService:
    user_repo = UserRepository(session)
    audit_repo = AuditRepository(session)
    return UserService(user_repo=user_repo, audit_repo=audit_repo)


def _user_id(value: str) -> UUID:
    try:
        return validate_uuid(value)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user ID") from exc


@router.get("/me", response_model=UserResponse, responses={401: {"model": HTTPErrorResponse}, 404: {"model": HTTPErrorResponse}})
async def get_current_user_info(
    user_service: UserService = Depends(get_user_service),
    current_user: User = Depends(get_current_user),
):
    """Get current user's information."""
    user = await user_service.get_user(current_user.id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserResponse.model_validate(user)


@router.get("/me/history", response_model=List[dict], responses={401: {"model": HTTPErrorResponse}})
async def get_user_history(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    user_service: UserService = Depends(get_user_service),
    current_user: User = Depends(get_current_user),
):
    """Get current user's watching history."""
    return await user_service.get_watch_history(current_user.id, skip=skip, limit=limit)


@router.get(
    "/",
    response_model=List[UserResponse],
    dependencies=[Depends(require_role("super_admin"))],
    responses={403: {"model": HTTPErrorResponse}},
)
async def get_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    tipo_plano: Optional[str] = Query(None),
    user_service: UserService = Depends(get_user_service),
):
    """Get users with optional subscription-plan filter. Requires super_admin."""
    if tipo_plano:
        validate_plan(tipo_plano)
        users = await user_service.get_users_by_plan(tipo_plano, skip=skip, limit=limit)
    else:
        users = await user_service.get_users(skip=skip, limit=limit)
    return [UserResponse.model_validate(user) for user in users]


@router.put(
    "/{user_id}/plan",
    response_model=UserResponse,
    dependencies=[Depends(require_role("super_admin")), Depends(require_recent_auth())],
    responses={400: {"model": HTTPErrorResponse}, 403: {"model": HTTPErrorResponse}, 404: {"model": HTTPErrorResponse}},
)
async def update_user_plan(
    user_id: str,
    plan_data: UserPlanUpdate,
    user_service: UserService = Depends(get_user_service),
    current_user: User = Depends(get_current_user),
):
    """Update another user's subscription plan. Requires super_admin."""
    try:
        user = await user_service.update_user_plan(
            _user_id(user_id),
            plan_data.novo_plano,
            actor_id=current_user.id,
            entitlement_reference=plan_data.entitlement_reference,
            change_reason=plan_data.change_reason,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid plan change") from exc
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserResponse.model_validate(user)


@router.put(
    "/{user_id}/role",
    response_model=UserResponse,
    dependencies=[Depends(require_role("super_admin")), Depends(require_recent_auth())],
    responses={400: {"model": HTTPErrorResponse}, 403: {"model": HTTPErrorResponse}, 404: {"model": HTTPErrorResponse}},
)
async def update_user_role(
    user_id: str,
    role_data: UserRoleUpdate,
    user_service: UserService = Depends(get_user_service),
    current_user: User = Depends(get_current_user),
):
    """Update another user's role. Requires super_admin."""
    try:
        user = await user_service.update_user_role(_user_id(user_id), role_data.role_id, actor_id=current_user.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role change") from exc
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserResponse.model_validate(user)

@router.post(
    "/me/sessions/revoke",
    response_model=UserResponse,
    dependencies=[Depends(require_recent_auth())],
    responses={401: {"model": HTTPErrorResponse}, 403: {"model": HTTPErrorResponse}, 404: {"model": HTTPErrorResponse}},
)
async def revoke_my_sessions(
    response: Response,
    user_service: UserService = Depends(get_user_service),
    current_user: User = Depends(get_current_user),
):
    """Revoke all current user's sessions by bumping session_version and clearing current browser cookies."""
    user = await user_service.revoke_all_sessions(current_user.id, actor_id=current_user.id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    clear_auth_cookies(response)
    return UserResponse.model_validate(user)


@router.put(
    "/{user_id}/status",
    response_model=UserResponse,
    dependencies=[Depends(require_role("super_admin")), Depends(require_recent_auth())],
    responses={400: {"model": HTTPErrorResponse}, 403: {"model": HTTPErrorResponse}, 404: {"model": HTTPErrorResponse}},
)
async def update_user_status(
    user_id: str,
    status_data: UserStatusUpdate,
    user_service: UserService = Depends(get_user_service),
    current_user: User = Depends(get_current_user),
):
    """Suspend, lock, reactivate or mark a user deleted. Requires super_admin."""
    try:
        user = await user_service.update_account_status(
            _user_id(user_id),
            status_data.account_status,
            actor_id=current_user.id,
            reason=status_data.reason,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid account status change") from exc
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserResponse.model_validate(user)

