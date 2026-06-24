"""Initialize local Docker database tables and default roles.

The project does not ship Alembic version files, so `alembic upgrade head` is a no-op.
This module creates the schemas/tables from SQLAlchemy metadata and seeds baseline RBAC roles.
"""
import asyncio

from sqlalchemy import text, select

from app.db.session import engine, AsyncSessionLocal
from app.models.base import Base
import app.models  # noqa: F401 - populate Base.metadata
from app.models.role_model import Role

DEFAULT_ROLES = {
    "super_admin": "Controle total",
    "content_manager": "Gerencia animes e uploads",
    "moderator": "Aprova comentarios",
    "premium_user": "Acesso premium",
    "free_user": "Acesso gratuito",
}


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.execute(text("CREATE SCHEMA IF NOT EXISTS app_audit"))
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        for name, description in DEFAULT_ROLES.items():
            existing = await session.execute(select(Role).where(Role.name == name))
            if existing.scalar_one_or_none() is None:
                session.add(Role(name=name, description=description))
        await session.commit()


if __name__ == "__main__":
    asyncio.run(init_db())
