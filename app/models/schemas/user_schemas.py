"""
Pydantic schemas for user-related requests and responses.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class UserBase(BaseModel):
    """Base user schema."""
    email: str
    tipo_plano: str


class UserCreate(UserBase):
    """User creation request schema."""
    pass


class UserUpdate(BaseModel):
    """User update request schema."""
    tipo_plano: Optional[str] = None


class UserResponse(UserBase):
    """User response schema."""
    id: str
    criado_em: datetime
    atualizado_em: datetime

    class Config:
        orm_mode = True