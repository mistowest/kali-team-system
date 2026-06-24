"""
Security dependencies for authentication and authorization.
"""
from typing import Optional
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from jose import JWTError

from app.db.session import get_db_session
from app.config.config import get_settings
from app.repo.user_repo import UserRepository
from app.models.user_model import User
from app.security.jwt_handler import decode_token
from app.security.token_blacklist import is_token_blacklisted


settings = get_settings()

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
    Dependency to get the current authenticated user.

    Validates the JWT token and retrieves the user from database.

    Args:
        token: JWT token from Authorization header
        session: Database session

    Returns:
        User: Current authenticated user

    Raises:
        HTTPException: If token is invalid or user not found
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # Decode token
        payload = decode_token(token)
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        # Check if token is blacklisted
        jti: str = payload.get("jti")
        if jti and is_token_blacklisted(jti):
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    # Get user from database
    user_repo = UserRepository(session)
    user = await user_repo.get(user_id)
    if user is None:
        raise credentials_exception
    return user


def require_role(*allowed_roles: str):
    """
    Dependency factory to require specific user roles.

    Args:
        *allowed_roles: Allowed role names

    Returns:
        Dependency function that checks user's role
    """
    async def role_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:
        # In real implementation, we would check the user's role from database/relationship
        # For this scaffold, we're assuming the role is in the token
        # TODO: Implement proper role checking from user model
        allowed = _normalize_allowed_values(allowed_roles)
        user_role = getattr(getattr(current_user, "role", None), "nome", None) or getattr(current_user, "role", None) or getattr(current_user, "role_name", None)
        if user_role not in allowed:  # This is a placeholder
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user
    return role_checker


def require_plan(*allowed_plans: str):
    """
    Dependency factory to require specific subscription plans.

    Args:
        *allowed_plans: Allowed plan names

    Returns:
        Dependency function that checks user's plan
    """
    async def plan_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:
        # In real implementation, we would check the user's plan from database
        # TODO: Implement proper plan checking from user model
        allowed = _normalize_allowed_values(allowed_plans)
        if current_user.tipo_plano not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Subscription plan required",
            )
        return current_user
    return plan_checker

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
