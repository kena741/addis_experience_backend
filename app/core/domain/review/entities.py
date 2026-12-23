from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from app.core.domain.commons.entities import BaseEntity


@dataclass(kw_only=True)
class ReviewEntity(BaseEntity):
    booking_id: UUID
    customer_id: UUID
    provider_id: UUID
    experience_id: UUID
    rating: int
    comment: str = ""
