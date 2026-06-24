"""
Pydantic schemas for authentication-related requests and responses.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class TokenBase(BaseModel):
    """Base token schema."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenResponse(TokenBase):
    """Token response schema."""
    expires_in: int


class TokenPayload(BaseModel):
    """JWT token payload schema."""
    sub: Optional[str] = None
    role: Optional[str] = None
    tipo_plano: Optional[str] = None
    exp: Optional[int] = None
    iat: Optional[int] = None
    jti: Optional[str] = None


class UserRegister(BaseModel):
    """User registration request schema."""
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(
        ...,
        min_length=8,
        max_length=100,
        description="User's password"
    )


class UserRegisterResponse(BaseModel):
    """User registration response schema."""
    id: str
    email: str
    tipo_plano: str
    criado_em: datetime
    mensagem: str = "User registered successfully"


class UserLogin(BaseModel):
    """User login request schema."""
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., description="User's password")


class UserLoginResponse(BaseModel):
    """User login response schema."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    tipo_plano: str
    expires_in: int


class RefreshTokenRequest(BaseModel):
    """Refresh token request schema."""
    refresh_token: str = Field(..., description="Valid refresh token")


class RefreshTokenResponse(BaseModel):
    """Refresh token response schema."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class LogoutResponse(BaseModel):
    """Logout response schema."""
    mensagem: str = "Successfully logged out"


class HTTPErrorResponse(BaseModel):
    """Standard HTTP error response schema."""
    detail: str