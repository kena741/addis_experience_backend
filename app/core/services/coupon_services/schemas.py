from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.schemas.common import Money, ORMModel


class CouponCreateSchema(BaseModel):
    code: str = Field(min_length=2, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    title: str = Field(min_length=1, max_length=200)
    percent: Decimal = Field(gt=0, le=100)
    max_discount: Decimal | None = Field(default=None, gt=0)
    min_order: Decimal | None = Field(default=None, ge=0)
    category_id: UUID | None = None
    expires_at: datetime | None = None
    max_uses: int | None = Field(default=None, ge=1)
    per_user_limit: int = Field(default=1, ge=1)
    is_active: bool = True


class CouponUpdateSchema(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    percent: Decimal | None = Field(default=None, gt=0, le=100)
    max_discount: Decimal | None = Field(default=None, gt=0)
    min_order: Decimal | None = Field(default=None, ge=0)
    category_id: UUID | None = None
    expires_at: datetime | None = None
    max_uses: int | None = Field(default=None, ge=1)
    per_user_limit: int | None = Field(default=None, ge=1)
    is_active: bool | None = None


class CouponOutputSchema(ORMModel):
    id: UUID
    code: str
    title: str
    percent: Money
    max_discount: Money | None
    min_order: Money | None
    category_id: UUID | None
    expires_at: datetime | None
    is_active: bool


class CouponAdminOutputSchema(CouponOutputSchema):
    max_uses: int | None
    per_user_limit: int
    used_count: int
    created_at: datetime


class CouponValidateSchema(BaseModel):
    code: str
    experience_id: UUID
    quantity: int = Field(default=1, ge=1)


class CouponQuoteSchema(BaseModel):
    code: str
    title: str
    percent: Money
    subtotal: Money
    discount: Money
    total: Money
