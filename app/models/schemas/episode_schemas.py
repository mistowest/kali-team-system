"""
Pydantic schemas for episode requests and responses.
"""
from datetime import datetime
from uuid import UUID
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.validators import validate_media_reference


class EpisodePublicBase(BaseModel):
    """Fields that are safe for public API responses."""
    numero: int = Field(..., gt=0, description="Episode number")
    premium_only: bool = Field(default=False, description="Whether episode requires premium subscription")


class EpisodeCreate(EpisodePublicBase):
    """Episode creation request schema for privileged users."""
    anime_id: UUID = Field(..., description="Foreign key to anime")
    url_midia_protegida: str = Field(..., description="Internal protected media storage key or allow-listed URL")

    @field_validator("url_midia_protegida")
    @classmethod
    def validate_media(cls, value: str) -> str:
        return validate_media_reference(value)


class EpisodeUpdate(BaseModel):
    """Episode update request schema for privileged users."""
    numero: Optional[int] = Field(None, gt=0)
    url_midia_protegida: Optional[str] = Field(None, max_length=500)
    premium_only: Optional[bool] = Field(None)

    @field_validator("url_midia_protegida")
    @classmethod
    def validate_media(cls, value: Optional[str]) -> Optional[str]:
        return validate_media_reference(value) if value is not None else value


class EpisodePublicResponse(EpisodePublicBase):
    """Episode response that intentionally omits protected media references."""
    id: UUID
    anime_id: UUID
    criado_em: datetime
    atualizado_em: datetime

    model_config = ConfigDict(from_attributes=True)


class EpisodeAdminResponse(EpisodePublicResponse):
    """Privileged response that includes the internal media reference."""
    url_midia_protegida: str


EpisodeResponse = EpisodePublicResponse


class EpisodeWatchResponse(BaseModel):
    """Response schema for player bootstrap endpoint.

    It returns a same-origin streaming endpoint, not a bearer-style signed URL.
    Authorization is rechecked when the media endpoint is requested.
    """
    stream_url: str = Field(..., description="Authenticated same-origin media endpoint")
    expires_in: int = Field(..., description="Client hint in seconds; server enforces session and media checks")
