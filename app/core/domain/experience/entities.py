from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from app.core.domain.commons.entities import BaseEntity


class ExperienceSort(StrEnum):
    RECOMMENDED = "recommended"
    RATING = "rating"
    PRICE_LOW = "price_low"
    PRICE_HIGH = "price_high"
    NEWEST = "newest"


@dataclass(kw_only=True)
class ExperienceEntity(BaseEntity):
    """A bookable experience (the customer app calls it a Service)."""

    provider_id: UUID
    category_id: UUID
    sub_category: str | None = None
    name: str
    description: str = ""
    price: Decimal
    discount_percent: Decimal = Decimal("0")
    prepay_percent: int = 0
    images: list[str] = field(default_factory=list)
    time_slots: list[str] = field(default_factory=list)
    duration_minutes: int | None = None
    max_quantity: int = 20
    location: str | None = None
    featured: bool = False
    recurring: bool = False
    is_active: bool = True
    rating: float = 0.0
    review_count: int = 0

    @property
    def final_price(self) -> Decimal:
        price = self.price * (Decimal(100) - self.discount_percent) / Decimal(100)
        return price.quantize(Decimal("0.01"))
