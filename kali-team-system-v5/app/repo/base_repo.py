"""
Base repository providing common CRUD operations.
"""
from typing import Generic, TypeVar, Type, List, Optional, Dict, Any
from uuid import UUID

from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase

ModelType = TypeVar("ModelType", bound=DeclarativeBase)


class BaseRepository(Generic[ModelType]):
    """
    Base repository with common CRUD operations.

    Type Parameters:
        ModelType: The SQLAlchemy model type
    """

    def __init__(self, model: Type[ModelType], session: AsyncSession):
        """
        Initialize repository with model and session.

        Args:
            model: SQLAlchemy model class
            session: Async database session
        """
        self.model = model
        self.session = session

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
        result = await self.session.execute(
            select(self.model).where(self.model.id == self._coerce_id(id))
        )
        return result.scalar_one_or_none()

    async def get_multi(
        self,
        skip: int = 0,
        limit: int = 100
    ) -> List[ModelType]:
        """
        Get multiple records with pagination.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List[ModelType]: List of records
        """
        result = await self.session.execute(
            select(self.model)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def create(self, obj_in: Dict[str, Any]) -> ModelType:
        """
        Create a new record.

        Args:
            obj_in: Dictionary of field values

        Returns:
            ModelType: Created record
        """
        db_obj = self.model(**obj_in)
        self.session.add(db_obj)
        await self.session.commit()
        await self.session.refresh(db_obj)
        return db_obj

    async def update(
        self,
        id: UUID,
        obj_in: Dict[str, Any]
    ) -> Optional[ModelType]:
        """
        Update a record by ID.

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

    async def count(self) -> int:
        """
        Count total number of records.

        Returns:
            int: Total count
        """
        result = await self.session.execute(
            select(self.model.id)
        )
        return len(result.scalars().all())