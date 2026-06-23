"""
Token blacklist for revoking refresh tokens.
"""

import time
from typing import Optional
import tinydb
from app.config.config import settings
from app.security.jwt_handler import decode_token

# In production, this would be replaced with Redis or database storage
# For simplicity, we're using TinyDB file-based storage
blacklist_db = tinydb.TinyDB("token_blacklist.json")
blacklist_table = blacklist_db.table("blacklisted_tokens")

class TokenBlacklist:
    """Manage blacklisted tokens (primarily refresh tokens)."""

    @staticmethod
    def add_token(jti: str, expires_at: Optional[float] = None) -> None:
        """
        Add a token to the blacklist.

        Args:
            jti: JWT ID (unique identifier) of token to blacklist
            expires_at: Optional expiration timestamp (for cleanup)
        """
        blacklist_table.insert({
            "jti": jti,
            "blacklisted_at": int(time.time()),
            "expires_at": expires_at
        })

    @staticmethod
    def is_blacklisted(jti: str) -> bool:
        """
        Check if a token is blacklisted.

        Args:
            jti: JWT ID to check

        Returns:
            True if blacklisted, False otherwise
        """
        # Clean up expired entries periodically (simplified)
        TokenBlacklist._cleanup_expired()

        result = blacklist_table.search(tinydb.Query().jti == jti)
        return len(result) > 0

    @staticmethod
    def _cleanup_expired() -> None:
        """Remove expired tokens from blacklist (simplified implementation)."""
        # In production, use Redis TTL or similar mechanism
        pass

def blacklist_token(token: str) -> None:
    """
    Blacklist a token by extracting its JTI.

    Args:
        token: JWT token to blacklist
    """
    payload = decode_token(token)
    if payload and "jti" in payload:
        TokenBlacklist.add_token(payload["jti"])

def is_token_blacklisted(token: str) -> bool:
    """
    Check if a token is blacklisted.

    Args:
        token: JWT token to check

    Returns:
        True if blacklisted, False otherwise
    """
    payload = decode_token(token)
    if payload and "jti" in payload:
        return TokenBlacklist.is_blacklisted(payload["jti"])
    return False