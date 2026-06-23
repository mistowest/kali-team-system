"""
Authorization policies for comment resources.
"""

from app.models.user_model import User
from app.models.comment_model import Comentario

class CommentPolicy:
    """Authorization policies for comment operations."""

    @staticmethod
    def can_create(user: User) -> bool:
        """Check if user can create comment."""
        # Any authenticated user can create comments
        return user.role in ["super_admin", "content_manager", "moderator", "premium_user", "free_user"]

    @staticmethod
    def can_edit(user: User, comment: Comentario) -> bool:
        """Check if user can edit comment."""
        # Users can edit their own comments
        # Moderators and admins can edit any comment
        return (
            user.role in ["super_admin", "moderator"] or
            str(comment.usuario_id) == str(user.id)
        )

    @staticmethod
    def can_delete(user: User, comment: Comentario) -> bool:
        """Check if user can delete comment."""
        # Similar to edit - owners or moderators/admins can delete
        return (
            user.role in ["super_admin", "moderator"] or
            str(comment.usuario_id) == str(user.id)
        )

    @staticmethod
    def can_moderate(user: User) -> bool:
        """Check if user can moderate (approve/reject) comments."""
        return user.role in ["super_admin", "moderator"]