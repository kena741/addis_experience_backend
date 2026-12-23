from __future__ import annotations

from dataclasses import dataclass

from app.core.domain.commons.entities import BaseEntity


@dataclass(kw_only=True)
class BannerEntity(BaseEntity):
    image_url: str
    title: str | None = None
    redirect_url: str | None = None
    sort_order: int = 0
    is_active: bool = True
    click_count: int = 0
