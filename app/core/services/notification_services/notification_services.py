from uuid import UUID

from app.core.domain.notification.entities import NotificationEntity
from app.core.domain.notification.protocols import NotificationRepositoryInterface


async def notify(
    repo: NotificationRepositoryInterface,
    user_id: UUID,
    title: str,
    body: str,
    *,
    kind: str = "general",
    data: dict | None = None,
) -> NotificationEntity:
    return await repo.create(NotificationEntity(user_id=user_id, title=title, body=body, kind=kind, data=data or {}))
