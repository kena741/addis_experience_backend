from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from app.core.domain.commons.entities import BaseEntity


class BookingStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    ON_GOING = "on_going"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class CancelledBy(StrEnum):
    CUSTOMER = "customer"
    PROVIDER = "provider"
    ADMIN = "admin"


@dataclass(kw_only=True)
class BookingEntity(BaseEntity):
    code: str
    customer_id: UUID
    provider_id: UUID
    experience_id: UUID
    experience_name: str
    scheduled_date: date
    time_slot: str
    address: str
    description: str = ""
    quantity: int = 1
    unit_price: Decimal
    subtotal: Decimal
    coupon_code: str | None = None
    coupon_discount: Decimal = Decimal("0")
    total: Decimal
    prepay_percent: int = 0
    paid_amount: Decimal = Decimal("0")
    status: BookingStatus = BookingStatus.PENDING
    start_otp: str
    reviewed: bool = False
    cancelled_by: CancelledBy | None = None
    cancel_reason: str | None = None
    accepted_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    cancelled_at: datetime | None = None
    provider_paid_out: Decimal = Decimal("0")

    @property
    def remaining_amount(self) -> Decimal:
        return max(self.total - self.paid_amount, Decimal("0"))

    @property
    def deposit_amount(self) -> Decimal:
        if self.prepay_percent <= 0:
            return self.total
        return (self.total * Decimal(self.prepay_percent) / Decimal(100)).quantize(Decimal("0.01"))
