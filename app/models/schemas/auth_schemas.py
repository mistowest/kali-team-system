"""
Pydantic schemas for authentication-related requests and responses.

Browser authentication is cookie-only. JWTs are set exclusively in HttpOnly cookies
and are never returned in JSON responses.
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.utils.validators import validate_password_strength


class TokenPayload(BaseModel):
    sub: Optional[str] = None
    role: Optional[str] = None
    tipo_plano: Optional[str] = None
    typ: Optional[str] = None
    exp: Optional[int] = None
    iat: Optional[int] = None
    nbf: Optional[int] = None
    jti: Optional[str] = None
    iss: Optional[str] = None
    aud: Optional[str] = None
    sv: Optional[int] = None
    sid: Optional[str] = None
    auth_time: Optional[int] = None
    admin_step_up_at: Optional[int] = None
    strong_mfa_at: Optional[int] = None


class UserRegister(BaseModel):
    model_config = ConfigDict(extra="allow")

    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., min_length=12, max_length=72, description="User's password")

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return validate_password_strength(value)


class UserRegisterResponse(BaseModel):
    id: str
    email: str
    tipo_plano: str
    criado_em: datetime
    mensagem: str = "User registered successfully"


class UserLogin(BaseModel):
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., description="User's password")


class UserLoginResponse(BaseModel):
    authenticated: bool = True
    user_id: str
    id: Optional[str] = None
    email: str
    tipo_plano: str
    effective_plan: str
    plan_status: str
    account_status: str
    plan_expires_at: Optional[datetime] = None
    mfa_enabled: bool = False
    expires_in: int


class RefreshTokenResponse(BaseModel):
    authenticated: bool = True
    expires_in: int


class LogoutResponse(BaseModel):
    mensagem: str = "Successfully logged out"


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=72)
    new_password: str = Field(..., min_length=12, max_length=72)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        return validate_password_strength(value)


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str = Field(..., min_length=32, max_length=256)
    new_password: str = Field(..., min_length=12, max_length=72)

    @field_validator("new_password")
    @classmethod
    def validate_reset_password(cls, value: str) -> str:
        return validate_password_strength(value)


class EmailVerificationConfirm(BaseModel):
    token: str = Field(..., min_length=32, max_length=256)


class EmailVerificationResendRequest(BaseModel):
    email: EmailStr


class GenericAuthMessage(BaseModel):
    mensagem: str


class HTTPErrorResponse(BaseModel):
    detail: str


class AdminMFAChallengeResponse(BaseModel):
    mensagem: str = "Admin step-up challenge sent"


class AdminMFAVerifyRequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=12)


class AdminMFAVerifyResponse(BaseModel):
    mensagem: str = "Admin step-up verified"


class AdminStrongMFAEnrollResponse(BaseModel):
    mensagem: str = "Strong admin MFA enrollment started"
    secret: str
    otpauth_url: str


class AdminStrongMFAVerifyRequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=8)


class AdminStrongMFAVerifyResponse(BaseModel):
    mensagem: str = "Strong admin MFA verified"
