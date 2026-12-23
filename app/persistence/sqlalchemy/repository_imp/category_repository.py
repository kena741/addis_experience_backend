from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select

from app.core.domain.category.entities import CategoryEntity
from app.core.domain.category.protocols import CategoryRepositoryInterface
from app.persistence.sqlalchemy.repository_imp._base import SessionRepository


class CategoryRepositoryImp(SessionRepository, CategoryRepositoryInterface):
    async def create(self, category: CategoryEntity) -> CategoryEntity:
        return await self._add(category)

    async def get_by_id(self, category_id: UUID) -> CategoryEntity | None:
        return await self.db_session.get(CategoryEntity, category_id)

    async def get_by_name(self, name: str) -> CategoryEntity | None:
        result = await self.db_session.execute(
            select(CategoryEntity).where(func.lower(CategoryEntity.name) == name.lower())
        )
        return result.scalar_one_or_none()

    async def list(self, *, active_only: bool) -> list[CategoryEntity]:
        stmt = select(CategoryEntity)
        if active_only:
            stmt = stmt.where(CategoryEntity.is_active.is_(True))
        result = await self.db_session.execute(stmt.order_by(CategoryEntity.sort_order, CategoryEntity.name))
        return list(result.scalars().all())

    async def update(self, category: CategoryEntity) -> CategoryEntity:
        return await self._save(category)

    async def delete(self, category: CategoryEntity) -> None:
        await self._remove(category)
