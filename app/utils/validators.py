"""
Custom validators for input validation.
"""
import re
import uuid
from typing import Any
from pydantic import validator


def validate_email_format(email: str) -> str:
    """
    Validate email format.

    Args:
        email: Email address to validate

    Returns:
        str: Validated email address

    Raises:
        ValueError: If email format is invalid
    """
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        raise ValueError("Invalid email format")
    return email


def validate_password_strength(password: str) -> str:
    """
    Validate password strength.

    Args:
        password: Password to validate

    Returns:
        str: Validated password

    Raises:
        ValueError: If password doesn't meet strength requirements
    """
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long")
    if len(password) > 100:
        raise ValueError("Password must not exceed 100 characters")
    # Optional: Add more complexity requirements
    # if not re.search(r"[A-Z]", password):
    #     raise ValueError("Password must contain at least one uppercase letter")
    # if not re.search(r"[a-z]", password):
    #     raise ValueError("Password must contain at least one lowercase letter")
    # if not re.search(r"\d", password):
    #     raise ValueError("Password must contain at least one digit")
    # if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
    #     raise ValueError("Password must contain at least one special character")
    return password


def sanitize_html(text: str) -> str:
    """
    Basic HTML sanitization to prevent XSS.

    Args:
        text: Text to sanitize

    Returns:
        str: Sanitized text
    """
    # Replace HTML special characters with entities
    html_escape_table = {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#x27;",
    }
    return "".join(html_escape_table.get(c, c) for c in text)


def validate_uuid(uuid_string: str) -> str:
    """
    Validate UUID format.

    Args:
        uuid_string: UUID string to validate

    Returns:
        str: Validated UUID string

    Raises:
        ValueError: If UUID format is invalid
    """
    try:
        # This will raise ValueError if invalid
        str(uuid.UUID(uuid_string))
        return uuid_string
    except ValueError:
        raise ValueError("Invalid UUID format")