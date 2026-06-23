"""
Security dependencies for FastAPI.
Handles authentication, authorization, and permission checking.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db_session
from app.security.jwt_handler import decode_token
from app.security.token_blacklist import is_token_blacklisted
from app.repo.user_repo import UserRepository
from app.models.user_model import User
from app.config.config import settings

# OAuth2 scheme for token extraction
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login")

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
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        # In a real implementation, we would fetch the user's role from database
        # For now, we're assuming the role is in the JWT token or we need to fetch it
        # This is a simplified version - in practice, you'd want to check the user's role_id
        # against the roles table

        # For this example, we'll assume role information comes from the token
        # In a complete implementation, you'd join with the roles table
        user_role = getattr(current_user, 'role', None)  # This would need to be properly implemented

        if user_role not in allowed_roles:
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
    def plan_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.tipo_plano not in allowed_plans:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient subscription level"
            )
        return current_user
    return plan_checker

# Specific dependencies for common checks
require_super_admin = require_role(["super_admin"])
require_content_manager = require_role(["content_manager", "super_admin"])
require_moderator = require_role(["moderator", "super_admin"])
require_premium = require_plan(["premium"])
require_free_or_premium = require_plan(["free", "premium"])  # Both plans can access free content