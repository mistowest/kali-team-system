"""
Custom validators for input validation.
"""

import re
import uuid
from typing import Any
from pydantic import validator

def validate_uuid(uuid_string: str) -> bool:
    """
    Validate UUID string format.

    Args:
        uuid_string: String to validate

    Returns:
        True if valid UUID, False otherwise
    """
    try:
        uuid_obj = uuid.UUID(uuid_string, version=4)
        return str(uuid_obj) == uuid_string
    except ValueError:
        return False

def validate_email_format(email: str) -> bool:
    """
    Validate email format (basic regex).

    Args:
        email: Email string to validate

    Returns:
        True if valid format, False otherwise
    """
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_password_strength(password: str) -> bool:
    """
    Validate password strength.
    Requires: at least 8 chars, 1 uppercase, 1 lowercase, 1 digit, 1 special char

    Args:
        password: Password string to validate

    Returns:
        True if strong enough, False otherwise
    """
    if len(password) < 8:
        return False
    if not re.search(r'[A-Z]', password):
        return False
    if not re.search(r'[a-z]', password):
        return False
    if not re.search(r'\d', password):
        return False
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False
    return True

def sanitize_html(text: str) -> str:
    """
    Basic HTML sanitization (remove tags).
    In production, use a proper library like bleach.

    Args:
        text: String to sanitize

    Returns:
        Sanitized string
    """
    # This is a very basic implementation
    # For production, use: import bleach; return bleach.clean(text)
    return re.sub(r'<[^>]*>', '', text)

class CommonValidators:
    """Collection of common validators for Pydantic models."""

    @staticmethod
    def validate_not_empty_string(value: str) -> str:
        """Validate that string is not empty or just whitespace."""
        if not value or not value.strip():
            raise ValueError("String cannot be empty")
        return value.strip()

    @staticmethod
    def validate_positive_int(value: int) -> int:
        """Validate that integer is positive."""
        if value <= 0:
            raise ValueError("Value must be positive")
        return value

    @staticmethod
    def validate_reasonable_length(value: str, max_length: int = 1000) -> str:
        """Validate string length is reasonable."""
        if len(value) > max_length:
            raise ValueError(f"String too long (max {max_length} characters)")
        return value