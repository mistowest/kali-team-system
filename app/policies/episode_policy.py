"""Episode policy defining access rules for episode-related operations."""
from typing import TYPE_CHECKING

from app.policies._roles import role_name

if TYPE_CHECKING:
    from app.models.user_model import User
    from app.models.episode_model import Episode


CONTENT_ROLES = {"content_manager", "super_admin"}
PRIVILEGED_PLAYBACK_ROLES = {"content_manager", "super_admin"}


class EpisodePolicy:
    """Policy for episode-related access control."""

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

    @staticmethod
    def can_watch(user: "User", episode: "Episode") -> bool:
        current_role = role_name(user)
        anime = getattr(episode, "anime", None)
        if anime is not None and anime.status_disponibilidade != "available" and current_role not in PRIVILEGED_PLAYBACK_ROLES:
            return False
        if current_role in PRIVILEGED_PLAYBACK_ROLES:
            return True
        if getattr(user, "tipo_plano", None) == "premium":
            return True
        return not episode.premium_only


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
