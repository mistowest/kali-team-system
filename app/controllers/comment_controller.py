"""
Comment controller handling comment-related HTTP endpoints.
"""
from __future__ import annotations

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.middleware.rate_limit_middleware import RateLimitMiddleware
from app.models.schemas.auth_schemas import HTTPErrorResponse
from app.models.schemas.comment_schemas import CommentCreate, CommentModerate, CommentResponse, CommentUpdate, PublicCommentResponse
from app.models.user_model import User
from app.repo.audit_repo import AuditRepository
from app.repo.comment_repo import CommentRepository
from app.security.dependencies import get_current_user, get_optional_public_user, get_user_role_name, require_role
from app.services.comment_service import CommentRateLimitExceeded, CommentService
from app.utils.validators import validate_uuid


router = APIRouter()


def get_comment_service(session: AsyncSession = Depends(get_db_session)) -> CommentService:
    comment_repo = CommentRepository(session)
    audit_repo = AuditRepository(session)
    return CommentService(comment_repo=comment_repo, audit_repo=audit_repo)


def _uuid_or_400(value: str, label: str) -> UUID:
    try:
        return validate_uuid(value)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid {label}") from exc


@router.get(
    "/user/me",
    response_model=List[CommentResponse],
    responses={401: {"model": HTTPErrorResponse}},
)
async def get_user_comments(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    comment_service: CommentService = Depends(get_comment_service),
    current_user: User = Depends(get_current_user),
):
    """Get comments created by the current user."""
    comments = await comment_service.get_comments_by_user(current_user.id, skip=skip, limit=limit)
    return [CommentResponse.model_validate(comment) for comment in comments]


@router.post(
    "/{episodio_id}",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": HTTPErrorResponse}, 401: {"model": HTTPErrorResponse}},
)
async def create_comment(
    request: Request,
    episodio_id: str,
    comment_data: CommentCreate,
    comment_service: CommentService = Depends(get_comment_service),
    current_user: User = Depends(get_current_user),
):
    """Create a comment on an episode. User identity always comes from the token."""
    comment_dict = comment_data.model_dump(exclude_unset=True)
    comment_dict["usuario_id"] = current_user.id
    comment_dict["episodio_id"] = _uuid_or_400(episodio_id, "episode ID")
    try:
        comment = await comment_service.create_comment(
            comment_dict,
            actor_id=current_user.id,
            user_tipo_plano=current_user.tipo_plano,
            user_role=get_user_role_name(current_user),
            plan_expires_at=current_user.plan_expires_at,
            client_addr=RateLimitMiddleware._client_ip(request),
        )
    except CommentRateLimitExceeded as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many comments") from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Episode not found") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot comment on this episode") from exc
    return CommentResponse.model_validate(comment)


@router.get(
    "/{episodio_id}",
    response_model=List[PublicCommentResponse],
    responses={400: {"model": HTTPErrorResponse}},
)
async def get_comments_by_episode(
    episodio_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    comment_service: CommentService = Depends(get_comment_service),
    current_user: User | None = Depends(get_optional_public_user),
):
    """Return approved comments. Premium episode comments require watch access."""
    try:
        comments = await comment_service.get_comments_by_episode(
            _uuid_or_400(episodio_id, "episode ID"),
            skip=skip,
            limit=limit,
            approved_only=True,
            user_tipo_plano=current_user.tipo_plano if current_user else "free",
            user_role=get_user_role_name(current_user) if current_user else None,
            plan_expires_at=current_user.plan_expires_at if current_user else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Episode not found") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Episode not found") from exc
    return [PublicCommentResponse.model_validate(comment) for comment in comments]


@router.get(
    "/{episodio_id}/moderation",
    response_model=List[CommentResponse],
    dependencies=[Depends(require_role("moderator", "super_admin"))],
    responses={400: {"model": HTTPErrorResponse}, 403: {"model": HTTPErrorResponse}},
)
async def get_comments_by_episode_for_moderation(
    episodio_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    comment_service: CommentService = Depends(get_comment_service),
):
    """Moderation endpoint that can return pending and rejected comments."""
    comments = await comment_service.get_comments_by_episode(
        _uuid_or_400(episodio_id, "episode ID"),
        skip=skip,
        limit=limit,
        approved_only=False,
    )
    return [CommentResponse.model_validate(comment) for comment in comments]


@router.put(
    "/{comment_id}",
    response_model=CommentResponse,
    responses={400: {"model": HTTPErrorResponse}, 403: {"model": HTTPErrorResponse}, 404: {"model": HTTPErrorResponse}},
)
async def update_comment(
    request: Request,
    comment_id: str,
    comment_data: CommentUpdate,
    comment_service: CommentService = Depends(get_comment_service),
    current_user: User = Depends(get_current_user),
):
    """Update comment text only when the user owns it. Moderators must use moderation endpoints."""
    cid = _uuid_or_400(comment_id, "comment ID")
    try:
        comment = await comment_service.update_comment_text_as_user(
            cid,
            comment_data.model_dump(exclude_unset=True),
            actor=current_user,
            client_addr=RateLimitMiddleware._client_ip(request),
        )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot modify this comment") from exc
    if not comment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
    return CommentResponse.model_validate(comment)


@router.delete(
    "/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={400: {"model": HTTPErrorResponse}, 403: {"model": HTTPErrorResponse}, 404: {"model": HTTPErrorResponse}},
)
async def delete_comment(
    request: Request,
    comment_id: str,
    comment_service: CommentService = Depends(get_comment_service),
    current_user: User = Depends(get_current_user),
):
    """Delete a comment only when the user owns it or has moderation role."""
    cid = _uuid_or_400(comment_id, "comment ID")
    try:
        deleted = await comment_service.delete_comment_as_user(cid, actor=current_user, client_addr=RateLimitMiddleware._client_ip(request))
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot delete this comment") from exc
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
    return None


@router.patch(
    "/{comment_id}/moderate",
    response_model=CommentResponse,
    dependencies=[Depends(require_role("moderator", "super_admin"))],
    responses={400: {"model": HTTPErrorResponse}, 403: {"model": HTTPErrorResponse}, 404: {"model": HTTPErrorResponse}},
)
async def moderate_comment(
    request: Request,
    comment_id: str,
    moderation_data: CommentModerate,
    comment_service: CommentService = Depends(get_comment_service),
    current_user: User = Depends(get_current_user),
):
    """Approve or reject a comment. Requires moderator or super_admin."""
    try:
        comment = await comment_service.moderate_comment(
            _uuid_or_400(comment_id, "comment ID"),
            moderation_data.aprovado,
            current_user.id,
            reason=moderation_data.reason,
            client_addr=RateLimitMiddleware._client_ip(request),
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Rejected comments require a moderation reason") from exc
    if not comment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
    return CommentResponse.model_validate(comment)
