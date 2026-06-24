"""
Episode routes for episode endpoints.
"""
from fastapi import APIRouter

from app.controllers.episode_controller import router as episode_router

router = APIRouter()
router.include_router(episode_router)

