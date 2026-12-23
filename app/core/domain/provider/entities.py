from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from app.core.domain.commons.entities import BaseEntity


@dataclass(kw_only=True)
class ProviderEntity(BaseEntity):
    """A business or guide that hosts experiences. Owned by one provider user."""

    user_id: UUID
    name: str
    about: str = ""
    address: str = ""
    phone: str | None = None
    email: str | None = None
    logo_url: str | None = None
    working_hours: str = "Mon – Sat · 8:00 AM – 6:00 PM"
    verified: bool = False
    is_active: bool = True
    rating: float = 0.0
    review_count: int = 0
    completed_jobs: int = 0
