from logging.config import fileConfig
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from alembic import context
import os
from pathlib import Path
from urllib.parse import quote

from app.models.base import Base
import app.models  # noqa: F401 - populate Base.metadata for Alembic

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def _read_secret_file(path: str | None) -> str | None:
    if not path:
        return None
    return Path(path).read_text(encoding="utf-8").strip()


def get_url() -> str:
    """Get database URL for Alembic without loading full application secrets."""
    explicit_url = os.getenv("ALEMBIC_DATABASE_URL")
    if explicit_url:
        return explicit_url
    server = os.getenv("POSTGRES_SERVER", "db")
    port = os.getenv("POSTGRES_PORT", "5432")
    database = os.getenv("POSTGRES_DB", "calangotube")
    username = os.getenv("POSTGRES_USER") or os.getenv("POSTGRES_MIGRATION_USER") or "calangotube_migrator"
    password = (
        _read_secret_file(os.getenv("POSTGRES_PASSWORD_FILE"))
        or _read_secret_file(os.getenv("POSTGRES_MIGRATION_PASSWORD_FILE"))
        or os.getenv("POSTGRES_PASSWORD")
        or os.getenv("POSTGRES_MIGRATION_PASSWORD")
    )
    if not password:
        raise RuntimeError("Alembic requires POSTGRES_PASSWORD[_FILE] or ALEMBIC_DATABASE_URL")
    return f"postgresql+asyncpg://{quote(username, safe='')}:{quote(password, safe='')}@{server}:{port}/{quote(database, safe='')}"


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Run migrations with connection."""
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations in 'online' mode with async engine."""
    connectable = create_async_engine(
        get_url(),
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    import asyncio
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
