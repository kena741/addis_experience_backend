from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select

from app.core.domain.coupon.entities import CouponEntity
from app.core.domain.coupon.protocols import CouponRepositoryInterface
from app.persistence.sqlalchemy.repository_imp._base import SessionRepository


class CouponRepositoryImp(SessionRepository, CouponRepositoryInterface):
    async def create(self, coupon: CouponEntity) -> CouponEntity:
        return await self._add(coupon)

    async def get_by_id(self, coupon_id: UUID) -> CouponEntity | None:
        return await self.db_session.get(CouponEntity, coupon_id)

    async def get_by_code(self, code: str, *, for_update: bool = False) -> CouponEntity | None:
        stmt = select(CouponEntity).where(func.upper(CouponEntity.code) == code.strip().upper())
        if for_update:
            stmt = stmt.with_for_update()
        result = await self.db_session.execute(stmt)
        return result.scalar_one_or_none()

    async def list(self, *, active_only: bool) -> list[CouponEntity]:
        stmt = select(CouponEntity)
        if active_only:
            stmt = stmt.where(CouponEntity.is_active.is_(True))
        result = await self.db_session.execute(stmt.order_by(CouponEntity.created_at.desc()))
        return list(result.scalars().all())

    async def update(self, coupon: CouponEntity) -> CouponEntity:
        return await self._save(coupon)

    async def delete(self, coupon: CouponEntity) -> None:
        await self._remove(coupon)
