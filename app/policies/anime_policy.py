"""
Anime policy defining access rules for anime-related operations.
"""
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.user_model import User
    from app.models.anime_model import Anime


class AnimePolicy:
    """
    Policy for anime-related access control.

    Defines who can perform what operations on anime resources.
    """

    @staticmethod
    def can_create(user: "User") -> bool:
        """
        Check if user can create anime.

        Args:
            user: Current user

        Returns:
            bool: True if user can create anime
        """
        return user.role in ("content_manager", "super_admin")

    @staticmethod
    def can_read(user: "User") -> bool:
        """
        Check if user can read anime.

        Args:
            user: Current user

        Returns:
            bool: True if user can read anime (all authenticated users)
        """
        return True  # All authenticated users can read anime

    @staticmethod
    def can_update(user: "User") -> bool:
        """
        Check if user can update anime.

        Args:
            user: Current user

        Returns:
            bool: True if user can update anime
        """
        return user.role in ("content_manager", "super_admin")

    @staticmethod
    def can_delete(user: "User") -> bool:
        """
        Check if user can delete anime.

        Args:
            user: Current user

        Returns:
            bool: True if user can delete anime
        """
        return user.role == "super_admin"


# Convenience functions for use in dependencies
def can_create_anime(user: "User") -> bool:
    return AnimePolicy.can_create(user)


def can_read_anime(user: "User") -> bool:
    return AnimePolicy.can_read(user)


def can_update_anime(user: "User") -> bool:
    return AnimePolicy.can_update(user)


def can_delete_anime(user: "User") -> bool:
    return AnimePolicy.can_delete(user)