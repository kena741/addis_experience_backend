from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.domain.booking.entities import BookingStatus, CancelledBy
from app.core.schemas.common import Money, ORMModel


class BookingCreateSchema(BaseModel):
    experience_id: UUID
    scheduled_date: date
    time_slot: str = Field(min_length=1, max_length=40)
    address: str = Field(min_length=1, max_length=500)
    description: str = Field(default="", max_length=2000)
    quantity: int = Field(default=1, ge=1)
    coupon_code: str | None = Field(default=None, max_length=40)


class PaymentOption(StrEnum):
    DEPOSIT = "deposit"
    FULL = "full"


class PaymentMethod(StrEnum):
    WALLET = "wallet"


class BookingPaySchema(BaseModel):
    option: PaymentOption = PaymentOption.FULL
    method: PaymentMethod = PaymentMethod.WALLET


class BookingCancelSchema(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class BookingStartSchema(BaseModel):
    otp: str = Field(min_length=4, max_length=6)


class PartySchema(BaseModel):
    id: UUID
    name: str
    phone: str | None = None
    image_url: str | None = None


class BookingOutputSchema(ORMModel):
    id: UUID
    code: str
    customer_id: UUID
    provider_id: UUID
    experience_id: UUID
    experience_name: str
    experience_image: str | None = None
    customer: PartySchema | None = None
    provider: PartySchema | None = None
    scheduled_date: date
    time_slot: str
    address: str
    description: str
    quantity: int
    unit_price: Money
    subtotal: Money
    coupon_code: str | None
    coupon_discount: Money
    total: Money
    prepay_percent: int
    deposit_amount: Money
    paid_amount: Money
    remaining_amount: Money
    status: BookingStatus
    start_otp: str | None = None
    reviewed: bool
    cancelled_by: CancelledBy | None
    cancel_reason: str | None
    accepted_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    cancelled_at: datetime | None
    created_at: datetime
