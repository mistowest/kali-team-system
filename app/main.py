"""
Main FastAPI application instance.
Configures routers, middleware, and exception handlers.
"""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
import logging

# Import the main API router
from app.routes import api_router

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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