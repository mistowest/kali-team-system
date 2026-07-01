"""Comment policy defining access rules for comment-related operations."""
from typing import TYPE_CHECKING

from app.policies._roles import role_name

if TYPE_CHECKING:
    from app.models.user_model import User
    from app.models.comment_model import Comment


MODERATION_ROLES = {"moderator", "super_admin"}


class CommentPolicy:
    """Policy for comment-related access control."""

    @staticmethod
    def can_create(user: "User") -> bool:
        return getattr(user, "account_status", "active") == "active"

    @staticmethod
    def can_read(user: "User") -> bool:
        return getattr(user, "account_status", "active") == "active"

    @staticmethod
    def can_update(user: "User", comment: "Comment") -> bool:
        return comment.usuario_id == user.id

    @staticmethod
    def can_delete(user: "User", comment: "Comment") -> bool:
        return comment.usuario_id == user.id or role_name(user) in MODERATION_ROLES

    @staticmethod
    def can_moderate(user: "User") -> bool:
        return role_name(user) in MODERATION_ROLES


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
