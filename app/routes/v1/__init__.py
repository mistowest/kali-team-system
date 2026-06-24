"""
API Router v1.
Includes all version 1 endpoints.
"""

from fastapi import APIRouter
from app.routes.v1 import auth_routes, anime_routes, episode_routes, user_routes, comment_routes

# Create the main router for v1
api_router = APIRouter()

# Include all routers
api_router.include_router(auth_routes.router)
api_router.include_router(anime_routes.router)
api_router.include_router(episode_routes.router)
api_router.include_router(user_routes.router)
api_router.include_router(comment_routes.router)