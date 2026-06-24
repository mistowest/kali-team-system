"""
Base repository class providing common CRUD operations.
"""

from typing import Generic, TypeVar, Type, Optional, List, Dict, Any
from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.base import Base

# Generic type for SQLAlchemy models
T = TypeVar("T", bound=Base)

class BaseRepository(Generic[T]):
    """Base repository with common CRUD operations."""

    def __init__(self, session: AsyncSession, model: Type[T]):
        self.session = session
        self.model = model

<<<<<<< HEAD:kali-team-system-v5/app/repo/base_repo.py
    def _coerce_id(self, id: UUID | str) -> UUID | str:
        """Coerce UUID strings to UUID objects for PostgreSQL UUID columns."""
        if isinstance(id, str):
            try:
                return UUID(id)
            except ValueError:
                return id
        return id

    async def get(self, id: UUID) -> Optional[ModelType]:
        """
        Get a record by ID.

        Args:
            id: Record ID

        Returns:
            ModelType | None: Found record or None
        """
=======
    async def get_by_id(self, id: str) -> Optional[T]:
        """Get a record by its ID."""
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/repo/base_repo.py
        result = await self.session.execute(
            select(self.model).where(self.model.id == self._coerce_id(id))
        )
        return result.scalar_one_or_none()

    async def get_all(self, limit: int = 100, offset: int = 0) -> List[T]:
        """Get all records with pagination."""
        result = await self.session.execute(
            select(self.model)
            .limit(limit)
            .offset(offset)
        )
        return result.scalars().all()

    async def create(self, obj_in: Dict[str, Any]) -> T:
        """Create a new record."""
        obj = self.model(**obj_in)
        self.session.add(obj)
        await self.session.commit()
        await self.session.refresh(obj)
        return obj

    async def update(self, id: str, obj_in: Dict[str, Any]) -> Optional[T]:
        """Update a record by ID."""
        obj = await self.get_by_id(id)
        if obj:
            for field, value in obj_in.items():
                if hasattr(obj, field):
                    setattr(obj, field, value)
            await self.session.commit()
            await self.session.refresh(obj)
        return obj

<<<<<<< HEAD:kali-team-system-v5/app/repo/base_repo.py
        Args:
            id: Record ID
            obj_in: Dictionary of field values to update

        Returns:
            ModelType | None: Updated record or None if not found
        """
        await self.session.execute(
            update(self.model)
            .where(self.model.id == self._coerce_id(id))
            .values(**obj_in)
        )
        await self.session.commit()
        return await self.get(id)

    async def delete(self, id: UUID) -> bool:
        """
        Delete a record by ID.

        Args:
            id: Record ID

        Returns:
            bool: True if deleted, False if not found
        """
        result = await self.session.execute(
            delete(self.model).where(self.model.id == self._coerce_id(id))
        )
        await self.session.commit()
        return result.rowcount > 0
=======
    async def delete(self, id: str) -> bool:
        """Delete a record by ID."""
        obj = await self.get_by_id(id)
        if obj:
            await self.session.delete(obj)
            await self.session.commit()
            return True
        return False
>>>>>>> 47e3b6e45e32f24429860ed922d42ea972fd013d:app/repo/base_repo.py

    async def count(self) -> int:
        """Count total records."""
        result = await self.session.execute(
            select(self.model.id)
        )
        return len(result.scalars().all())