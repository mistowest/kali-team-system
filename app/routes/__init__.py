"""
API Routes.
Includes all API versions.
"""

from fastapi import APIRouter
from app.routes.v1 import api_router as v1_router

# Create the main API router
api_router = APIRouter()

# Include version 1 router
api_router.include_router(v1_router, prefix="/api/v1")