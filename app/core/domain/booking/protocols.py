from __future__ import annotations

from typing import Generic, TypeVar
from uuid import UUID

from app.core.domain.booking.entities import BookingEntity, BookingStatus

SessionType = TypeVar("SessionType")


class BookingRepositoryInterface(Generic[SessionType]):
    async def create(self, booking: BookingEntity) -> BookingEntity: ...
    async def get_by_id(self, booking_id: UUID, *, for_update: bool = False) -> BookingEntity | None: ...
    async def update(self, booking: BookingEntity) -> BookingEntity: ...
    async def list(
        self,
        *,
        customer_id: UUID | None = None,
        provider_id: UUID | None = None,
        statuses: list[BookingStatus] | None = None,
        limit: int,
        offset: int,
    ) -> tuple[list[BookingEntity], int]: ...
    async def count_coupon_uses(self, customer_id: UUID, coupon_code: str) -> int: ...
    async def stats(self) -> dict[str, object]: ...
