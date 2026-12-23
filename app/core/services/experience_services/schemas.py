from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.schemas.common import Money, ORMModel
from app.core.services.provider_services.schemas import ProviderSummarySchema


class ExperienceCreateSchema(BaseModel):
    category_id: UUID
    sub_category: str | None = Field(default=None, max_length=100)
    name: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=10000)
    price: Decimal = Field(gt=0, decimal_places=2)
    discount_percent: Decimal = Field(default=Decimal("0"), ge=0, lt=100)
    prepay_percent: int = Field(default=0, ge=0, le=100)
    images: list[str] = Field(default_factory=list, max_length=20)
    time_slots: list[str] = Field(default_factory=list, max_length=48)
    duration_minutes: int | None = Field(default=None, gt=0)
    max_quantity: int = Field(default=20, ge=1, le=500)
    location: str | None = Field(default=None, max_length=500)
    recurring: bool = False
    is_active: bool = True


class ExperienceUpdateSchema(BaseModel):
    category_id: UUID | None = None
    sub_category: str | None = Field(default=None, max_length=100)
    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    price: Decimal | None = Field(default=None, gt=0, decimal_places=2)
    discount_percent: Decimal | None = Field(default=None, ge=0, lt=100)
    prepay_percent: int | None = Field(default=None, ge=0, le=100)
    images: list[str] | None = Field(default=None, max_length=20)
    time_slots: list[str] | None = Field(default=None, max_length=48)
    duration_minutes: int | None = Field(default=None, gt=0)
    max_quantity: int | None = Field(default=None, ge=1, le=500)
    location: str | None = Field(default=None, max_length=500)
    recurring: bool | None = None
    is_active: bool | None = None


class ExperienceAdminUpdateSchema(BaseModel):
    featured: bool | None = None
    is_active: bool | None = None


class ExperienceOutputSchema(ORMModel):
    id: UUID
    provider_id: UUID
    provider: ProviderSummarySchema | None = None
    category_id: UUID
    category_name: str | None = None
    sub_category: str | None
    name: str
    description: str
    price: Money
    discount_percent: Money
    final_price: Money
    prepay_percent: int
    images: list[str]
    time_slots: list[str]
    duration_minutes: int | None
    max_quantity: int
    location: str | None
    featured: bool
    recurring: bool
    is_active: bool
    rating: float
    review_count: int
    is_favourite: bool = False
    created_at: datetime
