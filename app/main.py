"""
Main FastAPI application entry point.
Creates the FastAPI instance, registers routers and middlewares.
"""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.middleware.cors import CORSMiddleware

from app.config.config import get_settings
from app.middleware.rate_limit_middleware import RateLimitMiddleware
from app.middleware.security_headers_middleware import SecurityHeadersMiddleware
from app.middleware.request_logging_middleware import RequestLoggingMiddleware
from app.middleware.csrf_middleware import CSRFMiddleware
from app.middleware.request_size_middleware import RequestSizeLimitMiddleware
from app.middleware.security_blocking_middleware import SecurityBlockingMiddleware
from app.jobs import token_purge_loop
from app.services.redis_client import ping_redis_or_raise, close_redis_client

# Import all routers to be registered
from app.routes.v1 import auth_routes, anime_routes, episode_routes, user_routes, comment_routes
from app.routes import media as media_routes
from app.routes import web as web_routes
from app.routes import honeypot as honeypot_routes
from app.routes import secure_source as secure_source_routes
from app.controllers import security_controller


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
        version=settings.APP_VERSION,
        docs_url="/docs" if settings.ENABLE_API_DOCS else None,
        redoc_url="/redoc" if settings.ENABLE_API_DOCS else None,
        openapi_url="/api/v1/openapi.json" if settings.ENABLE_API_DOCS else None,
    )

    # Add middlewares
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.ALLOWED_HOSTS)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "X-CSRF-Token"],
    )
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(CSRFMiddleware)
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(RequestSizeLimitMiddleware, max_body_bytes=settings.MAX_REQUEST_BODY_BYTES)
    app.add_middleware(SecurityBlockingMiddleware)


    @app.on_event("startup")
    async def _verify_required_backends() -> None:
        await ping_redis_or_raise()

    @app.on_event("shutdown")
    async def _close_required_backends() -> None:
        await close_redis_client()

    if settings.ENABLE_TOKEN_PURGE_JOB:
        @app.on_event("startup")
        async def _start_token_purge_job() -> None:
            import asyncio
            asyncio.create_task(token_purge_loop())

    # In production, frontend pages/assets are served by the edge web tier.
    # Keeping this disabled on the API process reduces accidental direct-exposure
    # surface and avoids divergent static/header behavior.
    if settings.SERVE_FRONTEND_FROM_API:
        app.mount("/static", StaticFiles(directory="web/static"), name="static")

    # Register API routers
    app.include_router(auth_routes.router, prefix="/api/v1/auth", tags=["auth"])
    app.include_router(anime_routes.router, prefix="/api/v1/animes", tags=["animes"])
    app.include_router(episode_routes.router, prefix="/api/v1/episodes", tags=["episodes"])
    app.include_router(user_routes.router, prefix="/api/v1/users", tags=["users"])
    app.include_router(comment_routes.router, prefix="/api/v1/comments", tags=["comments"])
    app.include_router(media_routes.router, prefix="/api/v1/media", tags=["media"])
    app.include_router(security_controller.router, prefix="/api/v1/security", tags=["security"])
    app.include_router(honeypot_routes.router, tags=["honeypot"])
    app.include_router(secure_source_routes.router, prefix="/api/v1/security", tags=["security-source"])

    # Register web routes only for local/development direct-backend access.
    if settings.SERVE_FRONTEND_FROM_API:
        app.include_router(web_routes.router)

    return app


# Create app instance
app = create_app()