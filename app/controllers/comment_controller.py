"""
Comment controller handling comment-related HTTP endpoints.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.services.comment_service import CommentService
from app.repo.comment_repo import CommentRepository
from app.repo.audit_repo import AuditRepository
from app.models.schemas.comment_schemas import (
    CommentCreate,
    CommentUpdate,
    CommentResponse,
    CommentModerate
)
from app.security.dependencies import get_current_user, require_role
from app.models.user_model import User
from app.models.schemas.auth_schemas import HTTPErrorResponse


router = APIRouter()


def get_comment_service(
    session: AsyncSession = Depends(get_db_session)
) -> CommentService:
    """
    Dependency to get comment service instance.

    Args:
        session: Database session

    Returns:
        CommentService: Comment service instance
    """
    comment_repo = CommentRepository(session)
    audit_repo = AuditRepository(session)
    return CommentService(comment_repo=comment_repo, audit_repo=audit_repo)


@router.post(
    "/{episodio_id}",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": HTTPErrorResponse},
        404: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def create_comment(
    episodio_id: str,
    comment_data: CommentCreate,
    comment_service: CommentService = Depends(get_comment_service),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new comment on an episode.

    Args:
        episodio_id: Episode ID
        comment_data: Comment creation data
        current_user: Current authenticated user

    Returns:
        CommentResponse: Created comment data
    """
    try:
        # In real implementation, we would set the user_id from current_user
        # and verify the episodio_id exists
        comment_dict = comment_data.dict()
        comment_dict["usuario_id"] = str(current_user.id)
        comment_dict["episodio_id"] = episodio_id
        comment = await comment_service.create_comment(comment_dict)
        return CommentResponse.from_orm(comment)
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
    "/{episodio_id}",
    response_model=List[CommentResponse],
    responses={
        404: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def get_comments_by_episode(
    episodio_id: str,
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    approved_only: bool = Query(False, description="Return only approved comments"),
    comment_service: CommentService = Depends(get_comment_service)
):
    """
    Get comments for a specific episode.

    Args:
        episodio_id: Episode ID
        skip: Number of records to skip
        limit: Maximum number of records to return
        approved_only: If True, return only approved comments

    Returns:
        List[CommentResponse]: List of comments for the episode
    """
    try:
        comments = await comment_service.get_comments_by_episode(
            episodio_id, skip=skip, limit=limit, approved_only=approved_only
        )
        return [CommentResponse.from_orm(comment) for comment in comments]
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
    "/user/me",
    response_model=List[CommentResponse],
    responses={
        401: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def get_user_comments(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    comment_service: CommentService = Depends(get_comment_service),
    current_user: User = Depends(get_current_user)
):
    """
    Get comments made by the current user.

    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return
        current_user: Current authenticated user

    Returns:
        List[CommentResponse]: List of comments made by the user
    """
    try:
        comments = await comment_service.get_comments_by_user(
            current_user.id, skip=skip, limit=limit
        )
        return [CommentResponse.from_orm(comment) for comment in comments]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.put(
    "/{comment_id}",
    response_model=CommentResponse,
    responses={
        400: {"model": HTTPErrorResponse},
        404: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def update_comment(
    comment_id: str,
    comment_data: CommentUpdate,
    comment_service: CommentService = Depends(get_comment_service),
    current_user: User = Depends(get_current_user)
):
    """
    Update an existing comment.

    Users can only update their own comments.

    Args:
        comment_id: Comment ID
        comment_data: Comment update data
        current_user: Current authenticated user

    Returns:
        CommentResponse: Updated comment data
    """
    try:
        # In real implementation, we would verify the comment belongs to current_user
        comment = await comment_service.update_comment(comment_id, comment_data.dict(exclude_unset=True))
        if not comment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comment not found"
            )
        return CommentResponse.from_orm(comment)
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
    "/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        404: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def delete_comment(
    comment_id: str,
    comment_service: CommentService = Depends(get_comment_service),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a comment.

    Users can only delete their own comments.

    Args:
        comment_id: Comment ID
        current_user: Current authenticated user

    Returns:
        None: 204 No Content on success
    """
    try:
        # In real implementation, we would verify the comment belongs to current_user
        deleted = await comment_service.delete_comment(comment_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comment not found"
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


@router.patch(
    "/{comment_id}/moderate",
    response_model=CommentResponse,
    dependencies=[Depends(require_role(["moderator", "super_admin"]))],
    responses={
        400: {"model": HTTPErrorResponse},
        403: {"model": HTTPErrorResponse},
        404: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def moderate_comment(
    comment_id: str,
    moderation_data: CommentModerate,
    comment_service: CommentService = Depends(get_comment_service),
    current_user: User = Depends(get_current_user)
):
    """
    Moderate (approve or reject) a comment.

    Requires moderator or super_admin role.

    Args:
        comment_id: Comment ID
        moderation_data: Moderation data (approved: boolean)
        current_user: Current authenticated user

    Returns:
        CommentResponse: Updated comment data
    """
    try:
        comment = await comment_service.moderate_comment(
            comment_id,
            moderation_data.aprovado,
            current_user.id
        )
        if not comment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comment not found"
            )
        return CommentResponse.from_orm(comment)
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