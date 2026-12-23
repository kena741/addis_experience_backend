from __future__ import annotations

from typing import Generic, TypeVar
from uuid import UUID

from app.core.domain.notification.entities import NotificationEntity

SessionType = TypeVar("SessionType")


class NotificationRepositoryInterface(Generic[SessionType]):
    async def create(self, notification: NotificationEntity) -> NotificationEntity: ...
    async def list_for_user(
        self, user_id: UUID, *, limit: int, offset: int
    ) -> tuple[list[NotificationEntity], int, int]: ...
    async def mark_read(self, user_id: UUID, notification_id: UUID | None) -> None: ...
    async def clear(self, user_id: UUID) -> None: ...
