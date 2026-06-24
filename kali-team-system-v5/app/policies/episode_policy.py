"""
Authorization policies for episode resources.
"""

from app.models.user_model import User
from app.models.episode_model import Episode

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
    def can_watch(user: User, episode: User:
        """Check if user can watch episode."""
        # Admins and content managers can watch everything
        if user.role in ["super_admin", "content_manager"]:
            return True
        # Premium users can watch any episode
        if user.tipo_plano == "premium":
            return True
        # Free users can only watch free episodes
        return not episode.premium_only