"""Import SQLAlchemy models so Base.metadata is complete."""
from app.models.role_model import Role
from app.models.user_model import User
from app.models.anime_model import Anime
from app.models.episode_model import Episode
from app.models.history_model import History
from app.models.comment_model import Comment
from app.models.audit_model import SecurityEventLog, UserChangesLog
from app.models.revoked_token_model import RevokedToken
from app.models.entitlement_model import PremiumEntitlementRedemption
from app.models.email_outbox_model import EmailOutbox
from app.models.comment_moderation_event_model import CommentModerationEvent

__all__ = [
    "Role",
    "User",
    "Anime",
    "Episode",
    "History",
    "Comment",
    "SecurityEventLog",
    "UserChangesLog",
    "RevokedToken",
    "PremiumEntitlementRedemption",
    "EmailOutbox",
    "CommentModerationEvent",
]
from app.models.admin_step_up_challenge_model import AdminStepUpChallenge

from app.models.security_ip_block_model import SecurityIPBlock, SecuritySignal
