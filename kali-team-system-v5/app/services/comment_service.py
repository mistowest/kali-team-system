"""
Comment service handling comment-related business logic.
"""
from typing import List, Optional
from uuid import UUID

from app.repo.comment_repo import CommentRepository
from app.models.comment_model import Comment
from app.repo.audit_repo import AuditRepository


class CommentService:
    """
    Service for comment-related business logic.

    Handles:
    - Comment creation, retrieval, update, deletion
    - Comment moderation (approval/rejection)
    - Business rules for comment management
    - Audit logging for comment operations
    """

    def __init__(
        self,
        comment_repo: CommentRepository,
        audit_repo: AuditRepository
    ):
        """
        Initialize comment service.

        Args:
            comment_repo: Comment repository instance
            audit_repo: Audit repository instance
        """
        self.comment_repo = comment_repo
        self.audit_repo = audit_repo

    async def create_comment(self, comment_data: dict) -> Comment:
        """
        Create a new comment.

        Args:
            comment_data: Dictionary containing comment attributes

        Returns:
            Comment: Created comment object
        """
        comment = await self.comment_repo.create(comment_data)

        # Log comment creation
        # await self.audit_repo.log_security_event(
        #     event_type="comment_created",
        #     severity="low",
        #     executing_user=user_id,
        #     details={
        #         "comment_id": str(comment.id),
        #         "episode_id": str(comment.episodio_id),
        #         "user_id": str(comment.usuario_id)
        #     }
        # )

        return comment

    async def get_comment(self, comment_id: UUID) -> Optional[Comment]:
        """
        Get comment by ID.

        Args:
            comment_id: Comment ID

        Returns:
            Comment | None: Found comment or None
        """
        return await self.comment_repo.get(comment_id)

    async def get_comments_by_episode(
        self,
        episodio_id: UUID,
        skip: int = 0,
        limit: int = 100,
        approved_only: bool = False
    ) -> List[Comment]:
        """
        Get comments for a specific episode.

        Args:
            episodio_id: Episode ID
            skip: Number of records to skip
            limit: Maximum number of records to return
            approved_only: If True, return only approved comments

        Returns:
            List[Comment]: List of comments for the episode
        """
        if approved_only:
            return await self.comment_repo.get_approved_comments(
                episodio_id, skip=skip, limit=limit
            )
        return await self.comment_repo.get_by_episode(
            episodio_id, skip=skip, limit=limit
        )

    async def get_comments_by_user(
        self,
        usuario_id: UUID,
        skip: int = 0,
        limit: int = 100
    ) -> List[Comment]:
        """
        Get comments made by a specific user.

        Args:
            usuario_id: User ID
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List[Comment]: List of comments made by the user
        """
        return await self.comment_repo.get_by_user(
            usuario_id, skip=skip, limit=limit
        )

    async def update_comment(
        self,
        comment_id: UUID,
        comment_data: dict
    ) -> Optional[Comment]:
        """
        Update an existing comment.

        Args:
            comment_id: Comment ID
            comment_data: Dictionary of fields to update

        Returns:
            Comment | None: Updated comment or None if not found
        """
        comment = await self.comment_repo.update(comment_id, comment_data)

        # Log comment update
        # if comment:
        #     await self.audit_repo.log_security_event(
        #         event_type="comment_updated",
        #         severity="low",
        #         executing_user=user_id,
        #         details={
        #             "comment_id": str(comment_id),
        #             "changes": comment_data
        #         }
        #     )

        return comment

    async def delete_comment(self, comment_id: UUID) -> bool:
        """
        Delete a comment.

        Args:
            comment_id: Comment ID

        Returns:
            bool: True if deleted, False if not found
        """
        result = await self.comment_repo.delete(comment_id)

        # Log comment deletion
        # if result:
        #     await self.audit_repo.log_security_event(
        #         event_type="comment_deleted",
        #         severity="medium",
        #         executing_user=user_id,
        #         details={"comment_id": str(comment_id)}
        #     )

        return result

    async def moderate_comment(
        self,
        comment_id: UUID,
        aprovado: bool,
        moderado_por: UUID
    ) -> Optional[Comment]:
        """
        Moderate (approve or reject) a comment.

        Args:
            comment_id: Comment ID
            aprovado: Whether to approve (True) or reject (False) the comment
            moderado_por: ID of the moderator performing the action

        Returns:
            Comment | None: Updated comment or None if not found
        """
        from datetime import datetime

        comment_data = {
            "aprovado_em": datetime.utcnow() if aprovado else None,
            "moderado_por": moderado_por
        }
        comment = await self.comment_repo.update(comment_id, comment_data)

        # Log comment moderation
        # if comment:
        #     event_type = "comment_approved" if aprovado else "comment_rejected"
        #     await self.audit_repo.log_security_event(
        #         event_type=event_type,
        #         severity="low",
        #         executing_user=moderado_por,
        #         details={
        #             "comment_id": str(comment_id),
        #             "moderated_by": str(moderado_por),
        #             "approved": aprovado
        #         }
        #     )

        return comment