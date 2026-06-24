"""
Pydantic schemas for authentication requests and responses.
"""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime

# User registration
class UserRegister(BaseModel):
    email: EmailStr = Field(..., example="user@example.com")
    password: str = Field(..., min_length=8, example="securepassword123")

# User login
class UserLogin(BaseModel):
    email: EmailStr = Field(..., example="user@example.com")
    password: str = Field(..., example="securepassword123")

# Token response
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

# Token refresh request
class TokenRefresh(BaseModel):
    refresh_token: str

# User response (what we return to client)
class UserResponse(BaseModel):
    id: str
    email: str  # Note: In real app, we wouldn't return actual email for security
    tipo_plano: str
    role: str
    criado_em: datetime

    class Config:
        from_attributes = True

# User update (for profile updates)
class UserUpdate(BaseModel):
    password: Optional[str] = Field(None, min_length=8)
    # Note: email and other fields would be handled separately for security

# Forgot password
class ForgotPassword(BaseModel):
    email: EmailStr = Field(..., example="user@example.com")

# Reset password
class ResetPassword(BaseModel):
    token: str = Field(..., example="reset-token-here")
    password: str = Field(..., min_length=8, example="newpassword123")