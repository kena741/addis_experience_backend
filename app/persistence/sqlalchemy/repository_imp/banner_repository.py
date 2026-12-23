from __future__ import annotations

from uuid import UUID

from sqlalchemy import select, update

from app.core.domain.banner.entities import BannerEntity
from app.core.domain.banner.protocols import BannerRepositoryInterface
from app.persistence.sqlalchemy.repository_imp._base import SessionRepository


class BannerRepositoryImp(SessionRepository, BannerRepositoryInterface):
    async def create(self, banner: BannerEntity) -> BannerEntity:
        return await self._add(banner)

    async def get_by_id(self, banner_id: UUID) -> BannerEntity | None:
        return await self.db_session.get(BannerEntity, banner_id)

    async def get_all(self, *, active_only: bool) -> list[BannerEntity]:
        stmt = select(BannerEntity)
        if active_only:
            stmt = stmt.where(BannerEntity.is_active.is_(True))
        result = await self.db_session.execute(stmt.order_by(BannerEntity.sort_order, BannerEntity.created_at))
        return list(result.scalars().all())

    async def update(self, banner: BannerEntity) -> BannerEntity:
        return await self._save(banner)

    async def delete(self, banner: BannerEntity) -> None:
        await self._remove(banner)

    async def increment_click_count(self, banner_id: UUID) -> None:
        await self.db_session.execute(
            update(BannerEntity)
            .where(BannerEntity.id == banner_id)
            .values(click_count=BannerEntity.click_count + 1)
            .execution_options(synchronize_session=False)
        )
