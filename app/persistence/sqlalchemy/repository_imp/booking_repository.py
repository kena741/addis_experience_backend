from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select

from app.core.domain.booking.entities import BookingEntity, BookingStatus
from app.core.domain.booking.protocols import BookingRepositoryInterface
from app.persistence.sqlalchemy.repository_imp._base import SessionRepository


class BookingRepositoryImp(SessionRepository, BookingRepositoryInterface):
    async def create(self, booking: BookingEntity) -> BookingEntity:
        return await self._add(booking)

    async def get_by_id(self, booking_id: UUID, *, for_update: bool = False) -> BookingEntity | None:
        stmt = select(BookingEntity).where(BookingEntity.id == booking_id)
        if for_update:
            stmt = stmt.with_for_update()
        result = await self.db_session.execute(stmt)
        return result.scalar_one_or_none()

    async def update(self, booking: BookingEntity) -> BookingEntity:
        return await self._save(booking)

    async def list(
        self,
        *,
        customer_id: UUID | None = None,
        provider_id: UUID | None = None,
        statuses: list[BookingStatus] | None = None,
        limit: int,
        offset: int,
    ) -> tuple[list[BookingEntity], int]:
        stmt = select(BookingEntity)
        if customer_id:
            stmt = stmt.where(BookingEntity.customer_id == customer_id)
        if provider_id:
            stmt = stmt.where(BookingEntity.provider_id == provider_id)
        if statuses:
            stmt = stmt.where(BookingEntity.status.in_(statuses))
        total = await self.db_session.scalar(select(func.count()).select_from(stmt.subquery()))
        result = await self.db_session.execute(
            stmt.order_by(BookingEntity.created_at.desc()).limit(limit).offset(offset)
        )
        return list(result.scalars().all()), int(total or 0)

    async def count_coupon_uses(self, customer_id: UUID, coupon_code: str) -> int:
        count = await self.db_session.scalar(
            select(func.count()).where(
                BookingEntity.customer_id == customer_id,
                BookingEntity.coupon_code == coupon_code,
                BookingEntity.status != BookingStatus.CANCELLED,
            )
        )
        return int(count or 0)

    async def stats(self) -> dict[str, object]:
        by_status = await self.db_session.execute(
            select(BookingEntity.status, func.count()).group_by(BookingEntity.status)
        )
        collected = await self.db_session.scalar(
            select(func.coalesce(func.sum(BookingEntity.paid_amount), 0)).where(
                BookingEntity.status != BookingStatus.CANCELLED
            )
        )
        gmv = await self.db_session.scalar(
            select(func.coalesce(func.sum(BookingEntity.total), 0)).where(
                BookingEntity.status == BookingStatus.COMPLETED
            )
        )
        return {
            "by_status": {str(s): int(c) for s, c in by_status.all()},
            "collected": float(collected or 0),
            "completed_value": float(gmv or 0),
        }
