"""
Pydantic schemas for anime-related requests and responses.
"""
<<<<<<< HEAD:kali-team-system-v5/app/models/schemas/anime_schemas.py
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
=======

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

# Anime response (what we return to client)
class AnimeResponse(BaseModel):
    id: str
    titulo: str
    sinopse: Optional[str] = None
    tags: List[str] = []
    status_disponibilidade: str
    criado_em: datetime
    atualizado_em: datetime

    class Config:
        from_attributes = True

# Anime list response (for paginated lists)
class AnimeListResponse(BaseModel):
    id: str
    titulo: str
    sinopse: Optional[str] = None
    tags: List[str] = []
    status_disponibilidade: str
    capa_url: str  # This would come from a service or computed property
    criado_em: datetime

    class Config:
        from_attributes = True

# Anime create request (for content_manager/super_admin)
class AnimeCreate(BaseModel):
    titulo: str = Field(..., min_length=1, max_length=255, example="Naruto")
    sinopse: Optional[str] = Field(None, example="A young ninja seeks recognition.")
    tags: List[str] = Field(default_factory=list, example=["action", "adventure", "shonen"])
    status_disponibilidade: str = Field(default="available", example="available")

# Anime update request
class AnimeUpdate(BaseModel):
    titulo: Optional[str] = Field(None, min_length=1, max_length=255)
    sinopse: Optional[str] = None
    tags: Optional[List[str]] = None
    status_disponibilidade: Optional[str] = None

# Anime filters for list endpoint
class AnimeFilter(BaseModel):
    status_disponibilidade: Optional[str] = None
    tags: Optional[List[str]] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/models/schemas/anime_schemas.py
