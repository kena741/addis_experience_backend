from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, or_, select

from app.core.domain.provider.entities import ProviderEntity
from app.core.domain.provider.protocols import ProviderRepositoryInterface
from app.persistence.sqlalchemy.repository_imp._base import SessionRepository


class ProviderRepositoryImp(SessionRepository, ProviderRepositoryInterface):
    async def create(self, provider: ProviderEntity) -> ProviderEntity:
        return await self._add(provider)

    async def get_by_id(self, provider_id: UUID) -> ProviderEntity | None:
        return await self.db_session.get(ProviderEntity, provider_id)

    async def get_by_ids(self, provider_ids: list[UUID]) -> list[ProviderEntity]:
        if not provider_ids:
            return []
        result = await self.db_session.execute(
            select(ProviderEntity).where(ProviderEntity.id.in_(set(provider_ids)))
        )
        return list(result.scalars().all())

    async def get_by_user_id(self, user_id: UUID) -> ProviderEntity | None:
        result = await self.db_session.execute(select(ProviderEntity).where(ProviderEntity.user_id == user_id))
        return result.scalar_one_or_none()

    async def update(self, provider: ProviderEntity) -> ProviderEntity:
        return await self._save(provider)

    async def list(
        self, *, q: str | None, verified: bool | None, include_inactive: bool, limit: int, offset: int
    ) -> tuple[list[ProviderEntity], int]:
        stmt = select(ProviderEntity)
        if not include_inactive:
            stmt = stmt.where(ProviderEntity.is_active.is_(True))
        if verified is not None:
            stmt = stmt.where(ProviderEntity.verified.is_(verified))
        if q:
            like = f"%{q.lower()}%"
            stmt = stmt.where(
                or_(func.lower(ProviderEntity.name).like(like), func.lower(ProviderEntity.address).like(like))
            )
        total = await self.db_session.scalar(select(func.count()).select_from(stmt.subquery()))
        result = await self.db_session.execute(
            stmt.order_by(ProviderEntity.rating.desc(), ProviderEntity.created_at.desc()).limit(limit).offset(offset)
        )
        return list(result.scalars().all()), int(total or 0)
