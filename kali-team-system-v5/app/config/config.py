"""
Application configuration using Pydantic Settings.
Loads configuration from environment variables and .env file.
"""
try:
    from pydantic import BaseSettings, PostgresDsn, Field
except ImportError:
    # For Pydantic v2
    from pydantic_settings import BaseSettings
    from pydantic import PostgresDsn, Field
from typing import Optional, List
import secrets


class Settings(BaseSettings):
    """Application settings."""

    # Application
    APP_NAME: str = "CalangoTube"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Security
    SECRET_KEY: str = secrets.token_urlsafe(32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database
    POSTGRES_SERVER: str = "db"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "calangotube"
    POSTGRES_PORT: int = 5432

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

    # Redis (for rate limiting, if implemented)
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379

    # Media storage (placeholder for external storage)
    MEDIA_STORAGE_URL: Optional[str] = None
    MEDIA_STORAGE_ACCESS_KEY: Optional[str] = None
    MEDIA_STORAGE_SECRET_KEY: Optional[str] = None
    MEDIA_STORAGE_BUCKET: Optional[str] = None

    # Email settings (for notifications)
    SMTP_TLS: bool = True
    SMTP_PORT: int = 587
    SMTP_HOST: Optional[str] = None
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    EMAILS_FROM_EMAIL: Optional[str] = None
    EMAILS_FROM_NAME: Optional[str] = Field(default="CalangoTube")

    # Testing
    TESTING: bool = False

    class Config:
        extra = "ignore"
        env_file = ".env"
        case_sensitive = True


def get_settings() -> Settings:
    """Get application settings."""
    return Settings()