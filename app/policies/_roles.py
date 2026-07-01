"""Small role helper for policy modules."""
from __future__ import annotations

from typing import Any


def role_name(user: Any) -> str | None:
    role = getattr(user, "role", None)
    if isinstance(role, str):
        return role
    if role is not None:
        return getattr(role, "name", None)
    return getattr(user, "role_name", None)
