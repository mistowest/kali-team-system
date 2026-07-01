"""
Pydantic schemas for comment-related requests and responses.
"""
from datetime import datetime
from uuid import UUID
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CommentBase(BaseModel):
    texto: str = Field(..., min_length=1, max_length=500, description="Comment text")


class CommentCreate(CommentBase):
    episodio_id: Optional[UUID] = Field(None, description="Foreign key to episode")


class CommentUpdate(BaseModel):
    texto: Optional[str] = Field(None, min_length=1, max_length=500)


class PublicCommentResponse(CommentBase):
    """Public comment DTO without internal user/moderator identifiers."""
    id: UUID
    episodio_id: UUID
    criado_em: datetime
    atualizado_em: datetime

    model_config = ConfigDict(from_attributes=True)


class CommentResponse(CommentBase):
    """Private/admin comment DTO."""
    id: UUID
    episodio_id: UUID
    usuario_id: UUID
    criado_em: datetime
    atualizado_em: datetime
    moderation_status: str
    aprovado_em: Optional[datetime] = None
    moderado_por: Optional[UUID] = None
    moderation_reason: Optional[str] = None
    moderation_version: int = 0

    model_config = ConfigDict(from_attributes=True)


class CommentModerate(BaseModel):
    aprovado: bool = Field(..., description="Whether to approve or reject the comment")
    reason: Optional[str] = Field(None, min_length=3, max_length=500, description="Moderator decision reason")

    @model_validator(mode="after")
    def validate_rejection_reason(self):
        if self.aprovado is False and not (self.reason and self.reason.strip()):
            raise ValueError("Rejected comments require a moderation reason")
        return self
