from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from app.core.domain.commons.entities import BaseEntity, utcnow


@dataclass(kw_only=True)
class CouponEntity(BaseEntity):
    code: str
    title: str
    percent: Decimal
    max_discount: Decimal | None = None
    min_order: Decimal | None = None
    category_id: UUID | None = None
    expires_at: datetime | None = None
    max_uses: int | None = None
    per_user_limit: int = 1
    used_count: int = 0
    is_active: bool = True

    def is_usable_now(self) -> bool:
        if not self.is_active:
            return False
        if self.expires_at is not None:
            expires = self.expires_at if self.expires_at.tzinfo else self.expires_at.replace(tzinfo=utcnow().tzinfo)
            if expires < utcnow():
                return False
        return self.max_uses is None or self.used_count < self.max_uses
