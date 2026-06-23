"""
Comment policy defining access rules for comment-related operations.
"""
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.user_model import User
    from app.models.comment_model import Comment


class CommentPolicy:
    """
    Policy for comment-related access control.

    Defines who can perform what operations on comment resources.
    """

    @staticmethod
    def can_create(user: "User") -> bool:
        """
        Check if user can create comments.

        Args:
            user: Current user

        Returns:
            bool: True if user can create comments
        """
        return True  # All authenticated users can create comments

    @staticmethod
    def can_read(user: "User") -> bool:
        """
        Check if user can read comments.

        Args:
            user: Current user

        Returns:
            bool: True if user can read comments
        """
        return True  # All authenticated users can read comments

    @staticmethod
    def can_update(user: "User", comment: "Comment") -> bool:
        """
        Check if user can update a comment.

        Users can only update their own comments.

        Args:
            user: Current user
            comment: Comment to check

        Returns:
            bool: True if user can update the comment
        """
        return comment.usuario_id == user.id

    @staticmethod
    def can_delete(user: "User", comment: "Comment") -> bool:
        """
        Check if user can delete a comment.

        Users can only delete their own comments.

        Args:
            user: Current user
            comment: Comment to check

        Returns:
            bool: True if user can delete the comment
        """
        return comment.usuario_id == user.id

    @staticmethod
    def can_moderate(user: "User") -> bool:
        """
        Check if user can moderate (approve/reject) comments.

        Args:
            user: Current user

        Returns:
            bool: True if user can moderate comments
        """
        return user.role in ("moderator", "super_admin")


# Convenience functions for use in dependencies
def can_create_comment(user: "User") -> bool:
    return CommentPolicy.can_create(user)


def can_read_comment(user: "User") -> bool:
    return CommentPolicy.can_read(user)


def can_update_comment(user: "User", comment: "Comment") -> bool:
    return CommentPolicy.can_update(user, comment)


def can_delete_comment(user: "User", comment: "Comment") -> bool:
    return CommentPolicy.can_delete(user, comment)


def can_moderate_comment(user: "User") -> bool:
    return CommentPolicy.can_moderate(user)