"""
Main FastAPI application entry point.
Creates the FastAPI instance, registers routers and middlewares.
"""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config.config import get_settings
from app.middleware.rate_limit_middleware import RateLimitMiddleware
from app.middleware.security_headers_middleware import SecurityHeadersMiddleware
from app.middleware.request_logging_middleware import RequestLoggingMiddleware

# Import all routers to be registered
from app.routes.v1 import auth_routes, anime_routes, episode_routes, user_routes, comment_routes
from app.routes import web as web_routes


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        FastAPI: Configured FastAPI application instance
    """
    settings = get_settings()

    app = FastAPI(
        title="CalangoTube API",
        description="Video streaming platform API (Netflix/Crunchyroll style)",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/api/v1/openapi.json"
    )

    # Add middlewares
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RateLimitMiddleware)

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