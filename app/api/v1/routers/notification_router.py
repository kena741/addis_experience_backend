from uuid import UUID

from fastapi import APIRouter, status

from app.api.v1.dependency import CurrentUser, NotificationRepo
from app.api.v1.pagination import Limit, Offset
from app.core.services.notification_services.schemas import NotificationOutputSchema, NotificationPageSchema

notification_router = APIRouter(prefix="/notifications", tags=["notifications"])


@notification_router.get("", response_model=NotificationPageSchema)
async def list_notifications(user: CurrentUser, repo: NotificationRepo, limit: Limit = 30, offset: Offset = 0):
    items, total, unread = await repo.list_for_user(user.id, limit=limit, offset=offset)
    return NotificationPageSchema(
        items=[NotificationOutputSchema.model_validate(n) for n in items],
        total=total,
        unread=unread,
        limit=limit,
        offset=offset,
    )


@notification_router.post("/read-all", status_code=status.HTTP_204_NO_CONTENT)
async def mark_all_read(user: CurrentUser, repo: NotificationRepo) -> None:
    await repo.mark_read(user.id, None)


@notification_router.post("/{notification_id}/read", status_code=status.HTTP_204_NO_CONTENT)
async def mark_read(notification_id: UUID, user: CurrentUser, repo: NotificationRepo) -> None:
    await repo.mark_read(user.id, notification_id)


@notification_router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def clear_notifications(user: CurrentUser, repo: NotificationRepo) -> None:
    await repo.clear(user.id)
