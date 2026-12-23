from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from app.core.domain.commons.entities import BaseEntity


@dataclass(kw_only=True)
class NotificationEntity(BaseEntity):
    user_id: UUID
    title: str
    body: str
    kind: str = "general"
    data: dict = field(default_factory=dict)
    read: bool = False
