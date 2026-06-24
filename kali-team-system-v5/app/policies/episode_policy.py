"""
Episode policy defining access rules for episode-related operations.
"""
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.user_model import User
    from app.models.episode_model import Episode


class EpisodePolicy:
    """
    Policy for episode-related access control.

    Defines who can perform what operations on episode resources,
    including business rules for content access based on subscription.
    """

    @staticmethod
    def can_create(user: "User") -> bool:
        """
        Check if user can create episodes.

        Args:
            user: Current user

        Returns:
            bool: True if user can create episodes
        """
        return user.role in ("content_manager", "super_admin")

    @staticmethod
    def can_read(user: "User") -> bool:
        """
        Check if user can read episodes (basic metadata).

        Args:
            user: Current user

        Returns:
            bool: True if user can read episode metadata
        """
        return True  # All authenticated users can read episode metadata

    @staticmethod
    def can_update(user: "User") -> bool:
        """
        Check if user can update episodes.

        Args:
            user: Current user

        Returns:
            bool: True if user can update episodes
        """
        return user.role in ("content_manager", "super_admin")

    @staticmethod
    def can_delete(user: "User") -> bool:
        """
        Check if user can delete episodes.

        Args:
            user: Current user

        Returns:
            bool: True if user can delete episodes
        """
        return user.role == "super_admin"

    @staticmethod
    def can_watch(user: "User", episode: "Episode") -> bool:
        """
        Check if user can watch an episode based on subscription plan.

        Implements the free vs premium business rule:
        - free_user: Can only watch episodes where premium_only = False
        - premium_user: Can watch any episode (free or premium)
        - content_manager/super_admin: Can watch any episode

        Args:
            user: Current user
            episode: Episode to check access for

        Returns:
            bool: True if user can watch the episode
        """
        # Admin and content managers can watch everything
        if user.role in ("super_admin", "content_manager"):
            return True

        # Premium users can watch anything
        if user.tipo_plano == "premium":
            return True

        # Free users can only watch non-premium content
        return not episode.premium_only


# Convenience functions for use in dependencies
def can_create_episode(user: "User") -> bool:
    return EpisodePolicy.can_create(user)


def can_read_episode(user: "User") -> bool:
    return EpisodePolicy.can_read(user)


def can_update_episode(user: "User") -> bool:
    return EpisodePolicy.can_update(user)


def can_delete_episode(user: "User") -> bool:
    return EpisodePolicy.can_delete(user)


def can_watch_episode(user: "User", episode: "Episode") -> bool:
    return EpisodePolicy.can_watch(user, episode)