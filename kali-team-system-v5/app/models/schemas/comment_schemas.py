"""
Pydantic schemas for comment-related requests and responses.
"""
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


class CommentModerate(BaseModel):
    """Comment moderation request schema."""
    aprovado: bool = Field(..., description="Whether to approve or reject the comment")