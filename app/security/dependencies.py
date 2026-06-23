"""
Security dependencies for authentication and authorization.
"""
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from jose import jwt, JWTError

from app.db.session import get_db_session
from app.config.config import get_settings
from app.repo.user_repo import UserRepository
from app.models.user_model import User
from app.security.jwt_handler import decode_token
from app.security.token_blacklist import is_token_blacklisted


settings = get_settings()

# OAuth2 scheme for token extraction
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login")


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
        if current_user.role not in allowed_roles:  # This is a placeholder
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
        if current_user.tipo_plano not in allowed_plans:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Subscription plan required",
            )
        return current_user
    return plan_checker