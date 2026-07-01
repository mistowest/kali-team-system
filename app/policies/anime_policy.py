"""Anime policy defining access rules for anime-related operations."""
from typing import TYPE_CHECKING

from app.policies._roles import role_name

if TYPE_CHECKING:
    from app.models.user_model import User


CONTENT_ROLES = {"content_manager", "super_admin"}


class AnimePolicy:
    """Policy for anime-related access control."""

    @staticmethod
    def can_create(user: "User") -> bool:
        return role_name(user) in CONTENT_ROLES

    @staticmethod
    def can_read(user: "User") -> bool:
        return True

    @staticmethod
    def can_update(user: "User") -> bool:
        return role_name(user) in CONTENT_ROLES

    @staticmethod
    def can_delete(user: "User") -> bool:
        return role_name(user) == "super_admin"


def can_create_anime(user: "User") -> bool:
    return AnimePolicy.can_create(user)


def can_read_anime(user: "User") -> bool:
    return AnimePolicy.can_read(user)


def can_update_anime(user: "User") -> bool:
    return AnimePolicy.can_update(user)


def can_delete_anime(user: "User") -> bool:
    return AnimePolicy.can_delete(user)
