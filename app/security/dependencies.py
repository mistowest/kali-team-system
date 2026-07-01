"""
Security dependencies for authentication and authorization.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.config import get_settings
from app.db.session import get_db_session
from app.repo.user_repo import UserRepository
from app.repo.token_blacklist_repo import TokenBlacklistRepository
from app.models.user_model import User
from app.security.cookies import access_cookie_name, get_cookie_strict
from app.security.jwt_handler import decode_access_token


bearer_scheme = HTTPBearer(auto_error=False)


def _normalize_allowed_values(values: tuple) -> set[str]:
    normalized: set[str] = set()
    for value in values:
        if isinstance(value, Iterable) and not isinstance(value, str):
            normalized.update(str(item) for item in value)
        else:
            normalized.add(str(value))
    return normalized


def get_user_role_name(user: User) -> str | None:
    role = getattr(user, "role", None)
    if role is None:
        return getattr(user, "role_name", None)
    if isinstance(role, str):
        return role
    return getattr(role, "name", None)


def _extract_cookie_access_token(request: Request) -> str | None:
    return get_cookie_strict(request, access_cookie_name())


def _extract_bearer_access_token(credentials: HTTPAuthorizationCredentials | None) -> str | None:
    if credentials and credentials.scheme.lower() == "bearer":
        return credentials.credentials
    return None


async def _load_user_from_access_token(token: str, session: AsyncSession) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        user_id: str | None = payload.get("sub")
        jti: str | None = payload.get("jti")
        token_session_version_raw = payload.get("sv")
        session_id = payload.get("sid")
        auth_time_raw = payload.get("auth_time") or payload.get("iat")
        admin_step_up_raw = payload.get("admin_step_up_at")
        strong_mfa_raw = payload.get("strong_mfa_at")
        if not user_id or not jti or token_session_version_raw is None or not session_id or not auth_time_raw or await TokenBlacklistRepository(session).is_revoked(jti):
            raise credentials_exception
        token_session_version = int(token_session_version_raw)
        parsed_user_id = UUID(user_id)
    except (JWTError, ValueError):
        raise credentials_exception

    user_repo = UserRepository(session)
    user = await user_repo.get(parsed_user_id)
    now = datetime.now(timezone.utc)
    if (
        user is None
        or user.account_status != "active"
        or (user.locked_until is not None and user.locked_until > now)
        or int(user.session_version or 0) != token_session_version
        or (get_settings().EMAIL_VERIFICATION_REQUIRED and user.email_verified_at is None)
    ):
        raise credentials_exception

    def _claim_datetime(value):
        if value is None:
            return None
        try:
            return datetime.fromtimestamp(int(value), tz=timezone.utc)
        except (TypeError, ValueError, OSError):
            return None

    user._auth_session_id = str(session_id)
    user._auth_time = _claim_datetime(auth_time_raw)
    user._admin_step_up_at = _claim_datetime(admin_step_up_raw)
    user._strong_mfa_at = _claim_datetime(strong_mfa_raw)
    if user._auth_time is None:
        raise credentials_exception
    return user


async def get_current_browser_user(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> User:
    """Authenticate browser routes by HttpOnly access cookie only."""
    token = _extract_cookie_access_token(request)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate credentials")
    return await _load_user_from_access_token(token, session)


async def get_current_api_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_db_session),
) -> User:
    """Authenticate non-browser API clients by Bearer token only."""
    token = _extract_bearer_access_token(credentials)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate credentials", headers={"WWW-Authenticate": "Bearer"})
    return await _load_user_from_access_token(token, session)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_db_session),
) -> User:
    """Default browser dependency. Bearer is accepted only when explicitly enabled.

    A request that supplies both cookie and Bearer credentials is rejected to
    avoid ambiguous principal selection across browser and API clients.
    """
    cookie_token = _extract_cookie_access_token(request)
    bearer_token = _extract_bearer_access_token(credentials)
    if cookie_token and bearer_token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Ambiguous authentication credentials")
    token = cookie_token
    if not token and get_settings().ENABLE_BEARER_AUTH:
        token = bearer_token
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate credentials", headers={"WWW-Authenticate": "Bearer"})
    return await _load_user_from_access_token(token, session)


async def get_optional_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_db_session),
) -> User | None:
    """Return the authenticated user when credentials are present; otherwise None."""
    cookie_token = _extract_cookie_access_token(request)
    bearer_token = _extract_bearer_access_token(credentials)
    if cookie_token and bearer_token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Ambiguous authentication credentials")
    token = cookie_token
    if not token and get_settings().ENABLE_BEARER_AUTH:
        token = bearer_token
    if not token:
        return None
    return await _load_user_from_access_token(token, session)


async def get_optional_public_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_db_session),
) -> User | None:
    """Best-effort auth for public read endpoints. Invalid cookies degrade to anonymous."""
    try:
        return await get_optional_current_user(request, credentials, session)
    except HTTPException as exc:
        if exc.status_code == status.HTTP_400_BAD_REQUEST:
            raise
        return None


def require_recent_auth():
    async def recent_auth_checker(current_user: User = Depends(get_current_user)) -> User:
        authenticated_at = getattr(current_user, "_auth_time", None)
        if authenticated_at is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Recent authentication required")
        if authenticated_at.tzinfo is None:
            authenticated_at = authenticated_at.replace(tzinfo=timezone.utc)
        settings = get_settings()
        if (datetime.now(timezone.utc) - authenticated_at).total_seconds() > settings.ADMIN_STEP_UP_MAX_AGE_SECONDS:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Recent authentication required")

        if get_user_role_name(current_user) == "super_admin":
            if settings.REQUIRE_STRONG_ADMIN_MFA:
                strong_at = getattr(current_user, "_strong_mfa_at", None)
                if not getattr(current_user, "mfa_enabled", False) or strong_at is None:
                    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Strong admin MFA required")
                if strong_at.tzinfo is None:
                    strong_at = strong_at.replace(tzinfo=timezone.utc)
                if (datetime.now(timezone.utc) - strong_at).total_seconds() > settings.ADMIN_MFA_MAX_AGE_SECONDS:
                    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Recent strong admin MFA required")
            if settings.REQUIRE_ADMIN_STEP_UP:
                step_up_at = getattr(current_user, "_admin_step_up_at", None)
                if step_up_at is None:
                    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Recent admin step-up required")
                if step_up_at.tzinfo is None:
                    step_up_at = step_up_at.replace(tzinfo=timezone.utc)
                if (datetime.now(timezone.utc) - step_up_at).total_seconds() > settings.ADMIN_MFA_MAX_AGE_SECONDS:
                    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Recent admin step-up required")
        return current_user

    return recent_auth_checker

def require_role(*allowed_roles: str):
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        allowed = _normalize_allowed_values(allowed_roles)
        user_role = get_user_role_name(current_user)
        if user_role not in allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return current_user

    return role_checker


def has_active_plan(user: User, required_plan: str) -> bool:
    if required_plan == "free":
        return True
    if user.tipo_plano != required_plan:
        return False
    expires_at = getattr(user, "plan_expires_at", None)
    if expires_at is not None:
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= datetime.now(timezone.utc):
            return False
    return True


def require_plan(*allowed_plans: str):
    async def plan_checker(current_user: User = Depends(get_current_user)) -> User:
        allowed = _normalize_allowed_values(allowed_plans)
        user_role = get_user_role_name(current_user)
        if user_role in {"super_admin", "content_manager"}:
            return current_user
        if not any(has_active_plan(current_user, plan) for plan in allowed):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Subscription plan required")
        return current_user

    return plan_checker


async def get_current_user_or_redirect(request: Request, session: AsyncSession = Depends(get_db_session)) -> User:
    token = _extract_cookie_access_token(request)
    if not token:
        raise HTTPException(status_code=status.HTTP_302_FOUND, headers={"Location": "/login"})
    try:
        return await _load_user_from_access_token(token, session)
    except HTTPException:
        raise HTTPException(status_code=status.HTTP_302_FOUND, headers={"Location": "/login"})
