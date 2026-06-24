"""
Application configuration using Pydantic Settings.
Loads environment variables from .env file.
"""

# For pydantic v2, BaseSettings is in pydantic_settings
# Field is still in pydantic
try:
    from pydantic_settings import BaseSettings
except ImportError:
    # Fallback for older versions
    from pydantic import BaseSettings

from pydantic import Field
from typing import Optional
import secrets

class Settings(BaseSettings):
    # Application
    APP_NAME: str = "CalangoTube"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/calangotube",
        env="DATABASE_URL",
        description="PostgreSQL connection URL (asyncpg)"
    )

    # Security
    SECRET_KEY: str = Field(
        default_factory=lambda: secrets.token_urlsafe(32),
        env="SECRET_KEY",
        description="Secret key for JWT encoding/decoding"
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    MEDIA_SIGNING_SECRET: str = Field(
        default="dev-secret-key-change-in-production",
        env="MEDIA_SIGNING_SECRET",
        description="Secret for signing media URLs"
    )

    # Media storage
    MEDIA_BASE_URL: str = Field(
        default="http://localhost:8000/storage",
        env="MEDIA_BASE_URL",
        description="Base URL for media storage"
    )

<<<<<<< HEAD:kali-team-system-v5/app/config/config.py
    @property
    def DATABASE_URL(self) -> str:
        return PostgresDsn.build(
            scheme="postgresql+asyncpg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_SERVER,
            port=self.POSTGRES_PORT,
            path=self.POSTGRES_DB,
        ).unicode_string()
=======
    # CORS origins
    BACKEND_CORS_ORIGINS: list[str] = []
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/config/config.py

    # Project URLs
    FRONTEND_URL: str = "http://localhost:3000"

    # Email settings (for notifications)
    SMTP_TLS: bool = True
    SMTP_PORT: int = 587
    SMTP_HOST: Optional[str] = None
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    EMAILS_FROM_EMAIL: Optional[str] = None
    EMAILS_FROM_NAME: Optional[str] = None

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"

    # Testing
    TESTING: bool = False

    class Config:
        extra = "ignore"
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # Ignore extra fields from environment

# Create settings instance
settings = Settings()