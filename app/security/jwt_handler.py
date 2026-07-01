"""
JWT token handling with explicit access/refresh token separation.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Union
import uuid

from jose import JWTError, jwt

from app.config.config import get_settings

settings = get_settings()

ACCESS_TOKEN_TYPE = "access"  # nosec B105
REFRESH_TOKEN_TYPE = "refresh"  # nosec B105


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _base_claims(subject: Union[str, Any], token_type: str, expire: datetime) -> dict[str, Any]:
    now = _now()
    return {
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "typ": token_type,
        "sub": str(subject),
        "jti": uuid.uuid4().hex,
        "iat": int(now.timestamp()),
        "nbf": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }


def create_access_token(
    *,
    subject: Union[str, Any],
    role: str,
    tipo_plano: str,
    session_version: int,
    session_id: str,
    auth_time: datetime | int | None = None,
    admin_step_up_at: datetime | int | None = None,
    strong_mfa_at: datetime | int | None = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a signed access token with session-scoped admin state."""
    expire = _now() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode = _base_claims(subject, ACCESS_TOKEN_TYPE, expire)

    def _ts(value: datetime | int | None) -> int | None:
        if value is None:
            return None
        if isinstance(value, int):
            return value
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return int(value.timestamp())

    auth_ts = _ts(auth_time) or int(to_encode["iat"])
    claims = {
        "role": role,
        "tipo_plano": tipo_plano,
        "sv": int(session_version),
        "sid": str(session_id),
        "auth_time": auth_ts,
    }
    step_ts = _ts(admin_step_up_at)
    if step_ts is not None:
        claims["admin_step_up_at"] = step_ts
    strong_ts = _ts(strong_mfa_at)
    if strong_ts is not None:
        claims["strong_mfa_at"] = strong_ts
    to_encode.update(claims)
    return jwt.encode(to_encode, settings.access_token_secret, algorithm=settings.ALGORITHM)


def create_refresh_token(
    *,
    subject: Union[str, Any],
    session_version: int,
    session_id: str,
    auth_time: datetime | int | None = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a signed refresh token bound to a logical browser session."""
    expire = _now() + (expires_delta or timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS))
    to_encode = _base_claims(subject, REFRESH_TOKEN_TYPE, expire)
    if isinstance(auth_time, datetime):
        if auth_time.tzinfo is None:
            auth_time = auth_time.replace(tzinfo=timezone.utc)
        auth_ts = int(auth_time.timestamp())
    elif isinstance(auth_time, int):
        auth_ts = auth_time
    else:
        auth_ts = int(to_encode["iat"])
    to_encode.update({"sv": int(session_version), "sid": str(session_id), "auth_time": auth_ts})
    return jwt.encode(to_encode, settings.refresh_token_secret, algorithm=settings.ALGORITHM)


def _decode_with_secret(token: str, secret: str, expected_type: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[settings.ALGORITHM],
            issuer=settings.JWT_ISSUER,
            audience=settings.JWT_AUDIENCE,
            options={"verify_aud": True, "verify_iss": True, "verify_nbf": True},
        )
    except JWTError as exc:
        raise JWTError("Invalid token") from exc

    if payload.get("typ") != expected_type:
        raise JWTError("Invalid token type")
    if not payload.get("sub") or not payload.get("jti"):
        raise JWTError("Missing required token claims")
    return payload


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate an access token only."""
    return _decode_with_secret(token, settings.access_token_secret, ACCESS_TOKEN_TYPE)


def decode_refresh_token(token: str) -> dict[str, Any]:
    """Decode and validate a refresh token only."""
    return _decode_with_secret(token, settings.refresh_token_secret, REFRESH_TOKEN_TYPE)


def decode_token(token: str) -> dict[str, Any]:
    """Backward-compatible alias for access token validation."""
    return decode_access_token(token)
