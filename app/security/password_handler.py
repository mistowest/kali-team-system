"""
Password hashing and verification using bcrypt.

bcrypt has a historical 72-byte password input limit. The context is configured
with truncate_error=True and application validation caps UTF-8 password bytes so
no environment can silently truncate user secrets.
"""
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__truncate_error=True)

# Static bcrypt hash used only to equalize login timing for unknown accounts.
DUMMY_PASSWORD_HASH = "$2b$12$TlbOaE6mRgvYwa9xQXqX7eYw3tOGK9sZ6vbDYVJYdWQ3t6I9hOVBu"  # nosec B105


def get_password_hash(password: str) -> str:
    """Hash a password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain text password against its hash."""
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except (ValueError, TypeError):
        return False
