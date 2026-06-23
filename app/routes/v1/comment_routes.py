"""
Comment routes.
Handles operations for comments on episodes.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session = get_db_session
from app.repo.comment_repo import CommentRepository
from app.models.comment_model import Comentario
from app.models.schemas.comment_schemas import CommentResponse, CommentCreate, CommentUpdate, CommentModerate, CommentListResponse
from app.security.dependencies import get_current_user, require_super_admin
from app.utils.response_wrapper import create_response
from datetime import datetime
import uuid

router = APIRouter()

@router.get("/{episode_id}/comments", response_model=dict)
async def get_episode_comments(
    episode_id: str,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user)
):
    """
    Get comments for an episode.
    """
    comment_repo = CommentRepository(session)

    # In a real implementation, you'd get approved comments for the episode
    # For now, we'll return mock data

    comments: List[CommentResponse] = [
        CommentResponse(
            id="comment_id_1",
            texto="Great episode!",
            aprovado_em=datetime.now(),
            criado_em=datetime.now()
        )
    ]

    comment_list = CommentListResponse(
        comentarios=comments,
        total=len(comments),
        page=1,
        page_size=20
    )

    return create_response(
        success=True,
        message="Comments retrieved successfully",
        data=comment_list.dict()
    )

@router.post("/{episode_id}/comments", status_code=status.HTTP_201_CREATED, response_model=dict)
async def create_comment(
    episode_id: str,
    comment_data: CommentCreate,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user)
):
    """
    Create a comment on an episode.
    """
    comment_repo = CommentRepository(session)

    # In a real implementation, you'd:
    # 1. Verify the episode exists
    # 2. Sanitize the comment text
    # 3. Create the comment in database
    # For now, we'll return mock data

    new_comment = CommentResponse(
        id="new_comment_id",
        texto=comment_data.texto,
        aprovado_em=None,  # Comments might need moderation
        criado_em=datetime.now()
    )

    return create_response(
        success=True,
        message="Comment created successfully",
        data=new_comment.dict()
    )

@router.patch("/{comment_id}/moderate", response_model=dict)
async def moderate_comment(
    comment_id: str,
    moderation_data: CommentModerate,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(require_super_admin)
):
    """
    Moderate (approve/reject) a comment.
    Requires moderator or super_admin role.
    """
    comment_repo = CommentRepository(session)

    # In a real implementation, you'd:
    # 1. Find the comment
    # 2. Update its approval status and moderator
    # 3. Save to database
    # For now, we'll return mock data

    moderated_comment = CommentResponse(
        id=comment_id,
        texto="Sample comment text",
        aprovado_em=datetime.now() if moderation_data.aprovado else None,
        criado_em=datetime.now()
    )

    return create_response(
        success=True,
        message="Comment moderated successfully",
        data=moderated_comment.dict()
    )

@router.put("/{comment_id}", response_model=dict)
async def update_comment(
    comment_id: str,
    comment_data: CommentUpdate,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user)
):
    """
    Update a comment.
    Users can only update their own comments.
    """
    comment_repo = CommentRepository(session)

    # In a real implementation, you'd:
    # 1. Check if the comment belongs to the current user
    # 2. Update the comment text
    # 3. Save to database
    # For now, we'll return mock data

    updated_comment = CommentResponse(
        id=comment_id,
        texto=comment_data.texto,
        aprovado_em=datetime.now(),  # Would preserve existing approval status
        criado_em=datetime.now()
    )

    return create_response(
        success=True,
        message="Comment updated successfully",
        data=updated_comment.dict()
    )

@router.delete("/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_comment(
    comment_id: str,
    session: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a comment.
    Users can only delete their own comments (or moderators/admins can delete any).
    """
    comment_repo = CommentRepository(session)

    # In a real implementation, you'd:
    # 1. Check if the comment belongs to the current user or if user is moderator/admin
    # 2. Delete the comment from database
    # For now, we'll just return success

    return None  # 204 No Content