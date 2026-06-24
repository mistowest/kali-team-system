"""
Comment routes for comment endpoints.
"""
from fastapi import APIRouter

from app.controllers.comment_controller import router as comment_router

router = APIRouter()
router.include_router(comment_router)

