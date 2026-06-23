"""
Pydantic schemas for anime-related requests and responses.
"""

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