"""
Pydantic schemas for user-related requests and responses.
"""
from datetime import datetime
from uuid import UUID
from typing import Optional
from pydantic import BaseModel, ConfigDict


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
    id: UUID
    criado_em: datetime
    atualizado_em: datetime

    model_config = ConfigDict(from_attributes=True)