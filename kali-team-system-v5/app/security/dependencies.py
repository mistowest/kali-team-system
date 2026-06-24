"""
Security dependencies for FastAPI.
Handles authentication, authorization, and permission checking.
"""
<<<<<<< HEAD:kali-team-system-v5/app/security/dependencies.py
from typing import Optional
from fastapi import Depends, HTTPException, status, Request
=======

from fastapi import Depends, HTTPException, status
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/security/dependencies.py
from fastapi.security import OAuth2PasswordBearer
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
<<<<<<< HEAD:kali-team-system-v5/app/security/dependencies.py
from jose import JWTError

=======
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/security/dependencies.py
from app.db.session import get_db_session
from app.security.jwt_handler import decode_token
from app.security.token_blacklist import is_token_blacklisted
from app.repo.user_repo import UserRepository
from app.models.user_model import User
from app.config.config import settings

# OAuth2 scheme for token extraction
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def _normalize_allowed_values(values: tuple) -> set[str]:
    """Accept either require_role("a", "b") or require_role(["a", "b"])."""
    normalized: set[str] = set()
    for value in values:
        if isinstance(value, (list, tuple, set)):
            normalized.update(str(item) for item in value)
        else:
            normalized.add(str(value))
    return normalized

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    session: AsyncSession = Depends(get_db_session)
) -> User:
    """
    Dependency to get the current authenticated user from JWT token.
    Raises HTTPException if token is invalid or user not found.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        # Decode token
        payload = decode_token(token)
        if payload is None:
            raise credentials_exception

        # Check token type
        if payload.get("type") != "access":
            raise credentials_exception

        # Check if token is blacklisted
        if is_token_blacklisted(token):
            raise credentials_exception

        # Get user ID from token
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception

    except Exception:
        raise credentials_exception

    # Get user from database
    user_repo = UserRepository(session)
    user = await user_repo.get_by_id(user_id)
    if user is None:
        raise credentials_exception

    return user

async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Dependency to get current active user.
    In this implementation, all users are considered active unless we add an is_active field.
    """
    return current_user

def require_role(allowed_roles: list[str]):
    """
    Dependency factory for role-based access control.

    Args:
        allowed_roles: List of role names that are allowed access

    Returns:
        Dependency function
    """
<<<<<<< HEAD:kali-team-system-v5/app/security/dependencies.py
    async def role_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:
        # In real implementation, we would check the user's role from database/relationship
        # For this scaffold, we're assuming the role is in the token
        # TODO: Implement proper role checking from user model
        allowed = _normalize_allowed_values(allowed_roles)
        user_role = getattr(getattr(current_user, "role", None), "nome", None) or getattr(current_user, "role", None) or getattr(current_user, "role_name", None)
        if user_role not in allowed:  # This is a placeholder
=======
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        # In a real implementation, we would fetch the user's role from database
        # For now, we're assuming the role is in the JWT token or we need to fetch it
        # This is a simplified version - in practice, you'd want to check the user's role_id
        # against the roles table

        # For this example, we'll assume role information comes from the token
        # In a complete implementation, you'd join with the roles table
        user_role = getattr(current_user, 'role', None)  # This would need to be properly implemented

        if user_role not in allowed_roles:
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/security/dependencies.py
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )
        return current_user
    return role_checker

def require_plan(allowed_plans: list[str]):
    """
    Dependency factory for plan-based access control.

    Args:
        allowed_plans: List of plan names that are allowed access

    Returns:
        Dependency function
    """
<<<<<<< HEAD:kali-team-system-v5/app/security/dependencies.py
    async def plan_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:
        # In real implementation, we would check the user's plan from database
        # TODO: Implement proper plan checking from user model
        allowed = _normalize_allowed_values(allowed_plans)
        if current_user.tipo_plano not in allowed:
=======
    def plan_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.tipo_plano not in allowed_plans:
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/security/dependencies.py
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient subscription level"
            )
        return current_user
    return plan_checker

<<<<<<< HEAD:kali-team-system-v5/app/security/dependencies.py
async def get_current_user_or_redirect(
    request: Request,
    session: AsyncSession = Depends(get_db_session)
) -> User:
    """Return the current user for web pages or redirect to /login."""
    auth_header = request.headers.get("Authorization", "")
    token = None
    if auth_header.lower().startswith("bearer "):
        token = auth_header.split(" ", 1)[1].strip()
    token = token or request.cookies.get("access_token")

    if not token:
        raise HTTPException(status_code=status.HTTP_302_FOUND, headers={"Location": "/login"})

    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        if not user_id:
            raise JWTError("missing subject")
        jti = payload.get("jti")
        if jti and is_token_blacklisted(jti):
            raise JWTError("blacklisted token")
        user_repo = UserRepository(session)
        user = await user_repo.get(user_id)
        if user is None:
            raise JWTError("user not found")
        return user
    except JWTError:
        raise HTTPException(status_code=status.HTTP_302_FOUND, headers={"Location": "/login"})
=======
# Specific dependencies for common checks
require_super_admin = require_role(["super_admin"])
require_content_manager = require_role(["content_manager", "super_admin"])
require_moderator = require_role(["moderator", "super_admin"])
require_premium = require_plan(["premium"])
require_free_or_premium = require_plan(["free", "premium"])  # Both plans can access free content
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/security/dependencies.py
