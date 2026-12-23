from __future__ import annotations

from dataclasses import dataclass, field

from app.core.domain.commons.entities import BaseEntity


@dataclass(kw_only=True)
class CategoryEntity(BaseEntity):
    name: str
    icon: str | None = None
    color: str | None = None
    sub_categories: list[str] = field(default_factory=list)
    sort_order: int = 0
    is_active: bool = True
