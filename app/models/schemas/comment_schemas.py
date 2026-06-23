"""
Pydantic schemas for comment-related requests and responses.
"""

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