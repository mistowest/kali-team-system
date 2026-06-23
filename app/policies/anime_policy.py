"""
Authorization policies for anime resources.
"""

from app.models.user_model import User
from app.models.anime_model import Anime

class AnimePolicy:
    """Authorization policies for anime operations."""

    @staticmethod
    def can_create(user: User) -> bool:
        """Check if user can create anime."""
        return user.role in ["super_admin", "content_manager"]

    @staticmethod
    def can_edit(user: User) -> bool:
        """Check if user can edit anime."""
        return user.role in ["super_admin", "content_manager"]

    @staticmethod
    def can_delete(user: User) -> bool:
        """Check if user can delete anime."""
        return user.role == "super_admin"

    @staticmethod
    def can_view(user: User, anime: Anime) -> bool:
        """Check if user can view anime."""
        # Anyone can view available anime
        if anime.status_disponibilidade == "available":
            return True
        # Only premium users can view coming_soon or unavailable (if applicable)
        # In a real app, you might have more complex logic here
        return user.tipo_plano == "premium"

class EpisodePolicy:
    """Authorization policies for episode operations."""

    @staticmethod
    def can_create(user: User) -> bool:
        """Check if user can create episode."""
        return user.role in ["super_admin", "content_manager"]

    @staticmethod
    def can_edit(user: User) -> bool:
        """Check if user can edit episode."""
        return user.role in ["super_admin", "content_manager"]

    @staticmethod
    def can_delete(user: User) -> bool:
        """Check if user can delete episode."""
        return user.role == "super_admin"

    @staticmethod
    def can_watch(user: User, episode) -> bool:
        """Check if user can watch episode."""
        # Admins and content managers can watch everything
        if user.role in ["super_admin", "content_manager"]:
            return True
        # Premium users can watch any episode
        if user.tipo_plano == "premium":
            return True
        # Free users can only watch free episodes
        return not episode.premium_only

class CommentPolicy:
    """Authorization policies for comment operations."""

    @staticmethod
    def can_create(user: User) -> bool:
        """Check if user can create comment."""
        # Any authenticated user can create comments
        return user.role in ["super_admin", "content_manager", "moderator", "premium_user", "free_user"]

    @staticmethod
    def can_edit(user: User, comment) -> bool:
        """Check if user can edit comment."""
        # Users can edit their own comments
        # Moderators and admins can edit any comment
        return (
            user.role in ["super_admin", "moderator"] or
            str(comment.usuario_id) == str(user.id)
        )

    @staticmethod
    def can_delete(user: User, comment) -> bool:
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