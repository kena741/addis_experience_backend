from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select

from app.core.domain.review.entities import ReviewEntity
from app.core.domain.review.protocols import ReviewRepositoryInterface
from app.persistence.sqlalchemy.repository_imp._base import SessionRepository


class ReviewRepositoryImp(SessionRepository, ReviewRepositoryInterface):
    async def create(self, review: ReviewEntity) -> ReviewEntity:
        return await self._add(review)

    async def list(
        self, *, experience_id: UUID | None = None, provider_id: UUID | None = None, limit: int, offset: int
    ) -> tuple[list[ReviewEntity], int]:
        stmt = select(ReviewEntity)
        if experience_id:
            stmt = stmt.where(ReviewEntity.experience_id == experience_id)
        if provider_id:
            stmt = stmt.where(ReviewEntity.provider_id == provider_id)
        total = await self.db_session.scalar(select(func.count()).select_from(stmt.subquery()))
        result = await self.db_session.execute(
            stmt.order_by(ReviewEntity.created_at.desc()).limit(limit).offset(offset)
        )
        return list(result.scalars().all()), int(total or 0)

    async def _aggregate(self, column, value: UUID) -> tuple[float, int]:
        row = (
            await self.db_session.execute(
                select(func.coalesce(func.avg(ReviewEntity.rating), 0), func.count()).where(column == value)
            )
        ).one()
        return round(float(row[0]), 2), int(row[1])

    async def aggregate_for_experience(self, experience_id: UUID) -> tuple[float, int]:
        return await self._aggregate(ReviewEntity.experience_id, experience_id)

    async def aggregate_for_provider(self, provider_id: UUID) -> tuple[float, int]:
        return await self._aggregate(ReviewEntity.provider_id, provider_id)
