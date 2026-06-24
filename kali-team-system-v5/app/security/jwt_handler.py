"""
JWT token handling for authentication.
"""

from datetime import datetime, timedelta
<<<<<<< HEAD:kali-team-system-v5/app/security/jwt_handler.py
from typing import Any, Optional, Union
import uuid
from jose import JWTError, jwt
=======
from typing import Optional, Dict, Any
import jwt
from passlib.context import CryptContext
from app.config.config import settings
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/security/jwt_handler.py

# JWT settings
ALGORITHM = "HS256"
access_token_expire_minutes = settings.ACCESS_TOKEN_EXPIRE_MINUTES
refresh_token_expire_days = settings.REFRESH_TOKEN_EXPIRE_DAYS

<<<<<<< HEAD:kali-team-system-v5/app/security/jwt_handler.py
settings = get_settings()


def create_access_token(
    *,
    subject: Union[str, Any],
    role: str,
    tipo_plano: str,
    expires_delta: Optional[timedelta] = None
) -> str:
=======
def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/security/jwt_handler.py
    """
    Create a JWT access token.

    Args:
        data: Data to encode in token (usually user info)
        expires_delta: Optional expiration time delta

    Returns:
        Encoded JWT string
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
<<<<<<< HEAD:kali-team-system-v5/app/security/jwt_handler.py
        expire = datetime.utcnow() + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "role": role,
        "tipo_plano": tipo_plano,
        "iat": datetime.utcnow(),
        "jti": uuid.uuid4().hex  # Unique token ID for blacklisting and replay protection
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def create_refresh_token(
    *,
    subject: Union[str, Any],
    expires_delta: Optional[timedelta] = None
) -> str:
=======
        expire = datetime.utcnow() + timedelta(minutes=access_token_expire_minutes)
    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def create_refresh_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/security/jwt_handler.py
    """
    Create a JWT refresh token.

    Args:
        data: Data to encode in token (usually user info)
        expires_delta: Optional expiration time delta

    Returns:
        Encoded JWT string
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
<<<<<<< HEAD:kali-team-system-v5/app/security/jwt_handler.py
        expire = datetime.utcnow() + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "iat": datetime.utcnow(),
        "jti": uuid.uuid4().hex  # Unique token ID for blacklisting and replay protection
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
=======
        expire = datetime.utcnow() + timedelta(days=refresh_token_expire_days)
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/security/jwt_handler.py
    return encoded_jwt

def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Decode and validate a JWT token.

    Args:
        token: JWT token string

    Returns:
        Decoded payload if valid, None otherwise
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        return payload
<<<<<<< HEAD:kali-team-system-v5/app/security/jwt_handler.py
    except JWTError as exc:
        raise JWTError("Invalid token") from exc
=======
    except jwt.PyJWTError:
        return None

def get_token_expiration(token: str) -> Optional[datetime]:
    """
    Get expiration time from a token.

    Args:
        token: JWT token string

    Returns:
        Expiration datetime if token is valid, None otherwise
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM], options={"verify_exp": False})
        exp_timestamp = payload.get("exp")
        if exp_timestamp:
            return datetime.fromtimestamp(exp_timestamp)
        return None
    except jwt.PyJWTError:
        return None
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/security/jwt_handler.py
