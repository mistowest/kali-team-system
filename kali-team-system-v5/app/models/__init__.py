"""Import SQLAlchemy models so Base.metadata is complete."""
from app.models.role_model import Role
from app.models.user_model import User
from app.models.anime_model import Anime
from app.models.episode_model import Episode
from app.models.history_model import History
from app.models.comment_model import Comment
from app.models.audit_model import SecurityEventLog, UserChangesLog

__all__ = [
    "Role",
    "User",
    "Anime",
    "Episode",
    "History",
    "Comment",
    "SecurityEventLog",
    "UserChangesLog",
]
