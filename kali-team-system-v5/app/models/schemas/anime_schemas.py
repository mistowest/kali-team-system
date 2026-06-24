"""
Pydantic schemas for anime-related requests and responses.
"""
from datetime import datetime
from uuid import UUID
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field


class AnimeBase(BaseModel):
    """Base anime schema."""
    titulo: str = Field(..., min_length=1, max_length=255, description="Anime title")
    sinopse: Optional[str] = Field(None, description="Anime summary/description")
    tags: Optional[List[str]] = Field(None, description="Tags for categorization")
    status_disponibilidade: str = Field(
        default="available",
        description="Availability status: available, coming_soon, unavailable"
    )


class AnimeCreate(AnimeBase):
    """Anime creation request schema."""
    pass


class AnimeUpdate(BaseModel):
    """Anime update request schema."""
    titulo: Optional[str] = Field(None, min_length=1, max_length=255)
    sinopse: Optional[str] = Field(None)
    tags: Optional[List[str]] = Field(None)
    status_disponibilidade: Optional[str] = Field(None)


class AnimeResponse(AnimeBase):
    """Anime response schema."""
    id: UUID
    criado_em: datetime
    atualizado_em: datetime

    model_config = ConfigDict(from_attributes=True)