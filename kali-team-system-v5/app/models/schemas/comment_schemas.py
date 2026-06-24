"""
Pydantic schemas for comment-related requests and responses.
"""
<<<<<<< HEAD:kali-team-system-v5/app/models/schemas/comment_schemas.py
from datetime import datetime
from uuid import UUID
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class CommentBase(BaseModel):
    """Base comment schema."""
    texto: str = Field(..., min_length=1, max_length=2000, description="Comment text")


class CommentCreate(CommentBase):
    """Comment creation request schema."""
    episodio_id: str = Field(..., description="Foreign key to episode")


class CommentUpdate(BaseModel):
    """Comment update request schema."""
    texto: Optional[str] = Field(None, min_length=1, max_length=2000)


class CommentResponse(CommentBase):
    """Comment response schema."""
    id: UUID
    episodio_id: UUID
    usuario_id: UUID
    criado_em: datetime
    atualizado_em: datetime
    aprovado_em: Optional[datetime] = None
    moderado_por: Optional[UUID] = None

    model_config = ConfigDict(from_attributes=True)
=======

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

# Comment response
class CommentResponse(BaseModel):
    id: str
    texto: str
    aprovado_em: Optional[datetime] = None
    criado_em: datetime
    atualizado_em: datetime

    class Config:
        from_attributes = True
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/models/schemas/comment_schemas.py

# Comment create request
class CommentCreate(BaseModel):
    texto: str = Field(..., min_length=1, max_length=1000, example="Great episode!")

# Comment update request (for editing own comment)
class CommentUpdate(BaseModel):
    texto: str = Field(..., min_length=1, max_length=1000)

# Comment moderation request (for moderator/super_admin)
class CommentModerate(BaseModel):
    aprovado: bool = Field(..., example=True)
    # moderado_por is set by the service from authenticated user

# Comment list response (for episode's comments)
class CommentListResponse(BaseModel):
    comentarios: list[CommentResponse]
    total: int
    page: int
    page_size: int