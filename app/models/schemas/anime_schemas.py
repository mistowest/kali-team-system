"""
Pydantic schemas for anime-related requests and responses.
"""
from datetime import datetime
from uuid import UUID
from typing import Optional, List

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.validators import validate_anime_status


class AnimeBase(BaseModel):
    titulo: str = Field(..., min_length=1, max_length=255, description="Anime title")
    sinopse: Optional[str] = Field(None, max_length=5000, description="Anime summary/description")
    tags: Optional[List[str]] = Field(default=None, description="Tags for categorization")
    status_disponibilidade: str = Field(default="available")

    @field_validator("status_disponibilidade")
    @classmethod
    def validate_status(cls, value: str) -> str:
        return validate_anime_status(value)

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: Optional[List[str]]) -> Optional[List[str]]:
        if value is None:
            return value
        if len(value) > 20:
            raise ValueError("Too many tags")
        cleaned: list[str] = []
        for tag in value:
            tag = tag.strip().lower()
            if not tag or len(tag) > 50:
                raise ValueError("Invalid tag")
            if not all(ch.isalnum() or ch in {"-", "_", " "} for ch in tag):
                raise ValueError("Invalid tag")
            cleaned.append(tag)
        return cleaned


class AnimeCreate(AnimeBase):
    pass


class AnimeUpdate(BaseModel):
    titulo: Optional[str] = Field(None, min_length=1, max_length=255)
    sinopse: Optional[str] = Field(None, max_length=5000)
    tags: Optional[List[str]] = Field(None)
    status_disponibilidade: Optional[str] = Field(None)

    @field_validator("status_disponibilidade")
    @classmethod
    def validate_status(cls, value: Optional[str]) -> Optional[str]:
        return validate_anime_status(value) if value is not None else value

    @field_validator("tags")
    @classmethod
    def validate_update_tags(cls, value: Optional[List[str]]) -> Optional[List[str]]:
        return AnimeBase.validate_tags(value)


class AnimeResponse(AnimeBase):
    id: UUID
    criado_em: datetime
    atualizado_em: datetime

    model_config = ConfigDict(from_attributes=True)
