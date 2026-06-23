"""
Pydantic schemas for episode-related requests and responses.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

# Episode response
class EpisodeResponse(BaseModel):
    id: str
    numero: int
    thumbnail_url: Optional[str] = None
    premium_only: bool = False
    criado_em: datetime

    class Config:
        from_attributes = True

# Episode list response (for anime's episodes)
class EpisodeListResponse(BaseModel):
    id: str
    numero: int
    thumbnail_url: Optional[str] = None
    premium_only: bool = False

    class Config:
        from_attributes = True

# Episode create request (for content_manager/super_admin)
class EpisodeCreate(BaseModel):
    numero: int = Field(..., gt=0, example=1)
    # url_midia_protegida is set by the service when media is uploaded
    thumbnail_url: Optional[str] = Field(None, example="https://storage.example.com/thumb.jpg")
    premium_only: bool = Field(default=False, example=False)

# Episode update request
class EpisodeUpdate(BaseModel):
    numero: Optional[int] = Field(None, gt=0)
    thumbnail_url: Optional[str] = None
    premium_only: Optional[bool] = None

# Watch response (signed URL for media)
class WatchResponse(BaseModel):
    signed_url: str = Field(..., example="https://storage.example.com/media.mp4?token=abc123")
    expires_in: int = Field(..., example=600)  # seconds

# Episode filters for list endpoint
class EpisodeFilter(BaseModel):
    premium_only: Optional[bool] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)