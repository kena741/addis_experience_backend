from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, or_, select

from app.core.domain.experience.entities import ExperienceEntity, ExperienceSort
from app.core.domain.experience.protocols import ExperienceFilter, ExperienceRepositoryInterface
from app.persistence.sqlalchemy.repository_imp._base import SessionRepository


class ExperienceRepositoryImp(SessionRepository, ExperienceRepositoryInterface):
    async def create(self, experience: ExperienceEntity) -> ExperienceEntity:
        return await self._add(experience)

    async def get_by_id(self, experience_id: UUID) -> ExperienceEntity | None:
        return await self.db_session.get(ExperienceEntity, experience_id)

    async def get_by_ids(self, experience_ids: list[UUID]) -> list[ExperienceEntity]:
        if not experience_ids:
            return []
        result = await self.db_session.execute(
            select(ExperienceEntity).where(ExperienceEntity.id.in_(set(experience_ids)))
        )
        return list(result.scalars().all())

    async def update(self, experience: ExperienceEntity) -> ExperienceEntity:
        return await self._save(experience)

    async def delete(self, experience: ExperienceEntity) -> None:
        await self._remove(experience)

    async def search(
        self, filters: ExperienceFilter, *, limit: int, offset: int
    ) -> tuple[list[ExperienceEntity], int]:
        e = ExperienceEntity
        stmt = select(e)
        if not filters.include_inactive:
            stmt = stmt.where(e.is_active.is_(True))
        if filters.q:
            like = f"%{filters.q.lower()}%"
            stmt = stmt.where(
                or_(
                    func.lower(e.name).like(like),
                    func.lower(e.description).like(like),
                    func.lower(e.sub_category).like(like),
                )
            )
        if filters.category_id:
            stmt = stmt.where(e.category_id == filters.category_id)
        if filters.sub_category:
            stmt = stmt.where(func.lower(e.sub_category) == filters.sub_category.lower())
        if filters.provider_id:
            stmt = stmt.where(e.provider_id == filters.provider_id)
        if filters.featured is not None:
            stmt = stmt.where(e.featured.is_(filters.featured))
        if filters.min_price is not None:
            stmt = stmt.where(e.price >= filters.min_price)
        if filters.max_price is not None:
            stmt = stmt.where(e.price <= filters.max_price)

        total = await self.db_session.scalar(select(func.count()).select_from(stmt.subquery()))

        order = {
            ExperienceSort.RATING: (e.rating.desc(), e.review_count.desc()),
            ExperienceSort.PRICE_LOW: (e.price.asc(),),
            ExperienceSort.PRICE_HIGH: (e.price.desc(),),
            ExperienceSort.NEWEST: (e.created_at.desc(),),
        }.get(filters.sort, (e.featured.desc(), e.rating.desc(), e.created_at.desc()))
        result = await self.db_session.execute(stmt.order_by(*order, e.id).limit(limit).offset(offset))
        return list(result.scalars().all()), int(total or 0)
