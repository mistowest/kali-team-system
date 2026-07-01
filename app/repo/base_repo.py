"""
Base repository providing common CRUD operations without owning transaction boundaries.
"""
from typing import Generic, TypeVar, Type, List, Optional, Dict, Any
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase

ModelType = TypeVar("ModelType", bound=DeclarativeBase)


class BaseRepository(Generic[ModelType]):
    """Common CRUD operations. Request/session layer owns commit/rollback."""

    def __init__(self, model: Type[ModelType], session: AsyncSession):
        self.model = model
        self.session = session

    def _coerce_id(self, id: UUID | str) -> UUID:
        if isinstance(id, UUID):
            return id
        return UUID(str(id))

    async def get(self, id: UUID) -> Optional[ModelType]:
        result = await self.session.execute(select(self.model).where(self.model.id == self._coerce_id(id)))
        return result.scalar_one_or_none()

    async def get_multi(self, skip: int = 0, limit: int = 100) -> List[ModelType]:
        result = await self.session.execute(select(self.model).order_by(self.model.id).offset(skip).limit(limit))
        return result.scalars().all()

    async def create(self, obj_in: Dict[str, Any]) -> ModelType:
        db_obj = self.model(**obj_in)
        self.session.add(db_obj)
        await self.session.flush()
        await self.session.refresh(db_obj)
        return db_obj

    async def update(self, id: UUID, obj_in: Dict[str, Any]) -> Optional[ModelType]:
        if not obj_in:
            return await self.get(id)
        await self.session.execute(update(self.model).where(self.model.id == self._coerce_id(id)).values(**obj_in))
        await self.session.flush()
        return await self.get(id)

    async def delete(self, id: UUID) -> bool:
        result = await self.session.execute(delete(self.model).where(self.model.id == self._coerce_id(id)))
        await self.session.flush()
        return result.rowcount > 0

    async def count(self) -> int:
        result = await self.session.execute(select(func.count()).select_from(self.model))
        return int(result.scalar_one())
