"""
Main FastAPI application instance.
Configures routers, middleware, and exception handlers.
"""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
<<<<<<< HEAD:kali-team-system-v5/app/main.py
=======
import logging
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/main.py

# Import the main API router
from app.routes import api_router

<<<<<<< HEAD:kali-team-system-v5/app/main.py
# Import all routers to be registered
from app.routes.v1 import auth_routes, anime_routes, episode_routes, user_routes, comment_routes
from app.routes import web as web_routes
=======
# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/main.py

# Create FastAPI instance
app = FastAPI(
    title="CalangoTube API",
    description="API for CalangoTube streaming platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Include routers
app.include_router(api_router)

# Mount static files (for serving frontend in production)
# app.mount("/static", StaticFiles(directory="web/static"), name="static")
# app.mount("/public", StaticFiles(directory="web/public"), name="public")

@app.on_event("startup")
async def startup_event():
    """Application startup event."""
    logger.info("Starting up CalangoTube API...")
    # Initialize database connection, run migrations, etc.
    # This will be handled by entrypoint.sh and Alembic

@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown event."""
    logger.info("Shutting down CalangoTube API...")

<<<<<<< HEAD:kali-team-system-v5/app/main.py
    # Serve frontend static assets when accessing the backend directly on port 8000
    app.mount("/static", StaticFiles(directory="web/static"), name="static")

    # Register API routers
    app.include_router(auth_routes.router, prefix="/api/v1/auth", tags=["auth"])
    app.include_router(anime_routes.router, prefix="/api/v1/animes", tags=["animes"])
    app.include_router(episode_routes.router, prefix="/api/v1/episodes", tags=["episodes"])
    app.include_router(user_routes.router, prefix="/api/v1/users", tags=["users"])
    app.include_router(comment_routes.router, prefix="/api/v1/comments", tags=["comments"])

    # Register web routes (for serving frontend pages)
    app.include_router(web_routes.router)

    return app


# Create app instance
app = create_app()
=======
@app.get("/")
async def root():
    """Root endpoint - health check."""
    return {
        "success": True,
        "message": "CalangoTube API is running",
        "data": {
            "version": "1.0.0",
            "docs": "/docs"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "success": True,
        "message": "Service is healthy",
        "data": {
            "status": "ok"
        }
    }
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/main.py
