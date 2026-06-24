"""
Anime routes for anime endpoints.
"""
from fastapi import APIRouter

from app.controllers.anime_controller import router as anime_router

router = APIRouter()
router.include_router(anime_router)

