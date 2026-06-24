"""
Token blacklist for tracking revoked refresh tokens.
In a production implementation, this would use a database or Redis.
For this scaffold, we're using an in-memory set.
"""
from typing import Set

# In-memory blacklist of token JTIs (JWT IDs)
# In production, this should be backed by Redis or database
_token_blacklist: Set[str] = set()


def is_token_blacklisted(token_jti: str) -> bool:
    """
    Check if a token is in the blacklist.

    Args:
        token_jti: JWT ID to check

    Returns:
        bool: True if token is blacklisted, False otherwise
    """
    return token_jti in _token_blacklist


def add_token_to_blacklist(token_jti: str) -> None:
    """
    Add a token to the blacklist.

    Args:
        token_jti: JWT ID to blacklist
    """
    _token_blacklist.add(token_jti)


def remove_token_from_blacklist(token_jti: str) -> None:
    """
    Remove a token from the blacklist.

    Args:
        token_jti: JWT ID to remove from blacklist
    """
    _token_blacklist.discard(token_jti)


def clear_blacklist() -> None:
    """
    Clear all tokens from the blacklist.
    Mainly useful for testing.
    """
    _token_blacklist.clear()