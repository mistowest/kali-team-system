"""
Pydantic schemas for episode-related requests and responses.
"""
from datetime import datetime
from uuid import UUID
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class EpisodeBase(BaseModel):
    """Base episode schema."""
    numero: int = Field(..., gt=0, description="Episode number")
    url_midia_protegida: str = Field(..., description="Protected media URL (internal use)")
    premium_only: bool = Field(
        default=False,
        description="Whether episode requires premium subscription"
    )


class EpisodeCreate(EpisodeBase):
    """Episode creation request schema."""
    anime_id: str = Field(..., description="Foreign key to anime")


class EpisodeUpdate(BaseModel):
    """Episode update request schema."""
    numero: Optional[int] = Field(None, gt=0)
    url_midia_protegida: Optional[str] = Field(None)
    premium_only: Optional[bool] = Field(None)


class EpisodeResponse(EpisodeBase):
    """Episode response schema."""
    id: UUID
    anime_id: UUID
    criado_em: datetime
    atualizado_em: datetime

    model_config = ConfigDict(from_attributes=True)


class EpisodeWatchResponse(BaseModel):
    """Response schema for episode watch endpoint (returns signed URL)."""
    signed_url: str = Field(..., description="Temporary signed URL for media access")
    expires_in: int = Field(..., description="Seconds until URL expires")