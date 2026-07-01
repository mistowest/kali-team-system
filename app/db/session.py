"""
Database session management.
Creates async engine and sessionmaker for PostgreSQL.
"""
import asyncio
import logging
from collections.abc import Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from app.config.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)

PostCommitTask = Callable[[], Awaitable[None]]


def add_post_commit_task(session: AsyncSession, task: PostCommitTask) -> None:
    """Register an async callback that is scheduled only after commit succeeds.

    Used for non-transactional side effects such as SMTP delivery. The callback
    must open its own database session if it needs to update durable state.
    """
    session.info.setdefault("post_commit_tasks", []).append(task)


async def _execute_post_commit_task(task: PostCommitTask) -> None:
    try:
        await task()
    except Exception:
        logger.exception("post-commit task failed")


def _schedule_post_commit_tasks(session: AsyncSession) -> None:
    tasks = list(session.info.pop("post_commit_tasks", []))
    for task in tasks:
        asyncio.create_task(_execute_post_commit_task(task))


def _discard_post_commit_tasks(session: AsyncSession) -> None:
    session.info.pop("post_commit_tasks", None)

engine = create_async_engine(settings.DATABASE_URL, echo=settings.DEBUG, future=True, pool_pre_ping=True)

AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False, autocommit=False, autoflush=False)


async def get_db_session() -> AsyncSession:
    """Yield one request-scoped transaction."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
            _schedule_post_commit_tasks(session)
        except Exception:
            _discard_post_commit_tasks(session)
            await session.rollback()
            raise
        finally:
            await session.close()
