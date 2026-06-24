"""
Pydantic schemas for user-related requests and responses.
"""
<<<<<<< HEAD:kali-team-system-v5/app/models/schemas/user_schemas.py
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
=======

from pydantic import BaseModel
from typing import Optional
from datetime import datetime

# User profile response
class UserProfile(BaseModel):
    id: str
    email: str  # In production, this might be hashed or obscured
    tipo_plano: str
    role: str
    criado_em: datetime
    atualizado_em: datetime

    class Config:
        from_attributes = True

# User history response
class UserHistoryItem(BaseModel):
    episodio_id: str
    anime_titulo: str
    episodio_numero: int
    tempo_parada: int
    atualizado_em: datetime

    class Config:
        from_attributes = True

# User history list response
class UserHistoryResponse(BaseModel):
    historico: list[UserHistoryItem]
    total: int
    page: int
    page_size: int

# User update request
class UserUpdateRequest(BaseModel):
    # Note: For security, email changes might require verification
    # Password changes would be handled via separate endpoint
    pass

# For admin/super admin - creating/updating users
class UserCreateAdmin(BaseModel):
    email: str
    password: str
    role: str
    tipo_plano: str = "free"

class UserUpdateAdmin(BaseModel):
    email: Optional[str] = None
    password: Optional[str] = None
    role: Optional[str] = None
    tipo_plano: Optional[str] = None
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/models/schemas/user_schemas.py
