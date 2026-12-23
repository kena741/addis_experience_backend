from __future__ import annotations

from uuid import UUID

from sqlalchemy import delete, func, select, update

from app.core.domain.notification.entities import NotificationEntity
from app.core.domain.notification.protocols import NotificationRepositoryInterface
from app.persistence.sqlalchemy.repository_imp._base import SessionRepository


class NotificationRepositoryImp(SessionRepository, NotificationRepositoryInterface):
    async def create(self, notification: NotificationEntity) -> NotificationEntity:
        return await self._add(notification)

    async def list_for_user(
        self, user_id: UUID, *, limit: int, offset: int
    ) -> tuple[list[NotificationEntity], int, int]:
        base = select(NotificationEntity).where(NotificationEntity.user_id == user_id)
        total = await self.db_session.scalar(select(func.count()).select_from(base.subquery()))
        unread = await self.db_session.scalar(
            select(func.count()).where(NotificationEntity.user_id == user_id, NotificationEntity.read.is_(False))
        )
        result = await self.db_session.execute(
            base.order_by(NotificationEntity.created_at.desc()).limit(limit).offset(offset)
        )
        return list(result.scalars().all()), int(total or 0), int(unread or 0)

    async def mark_read(self, user_id: UUID, notification_id: UUID | None) -> None:
        stmt = update(NotificationEntity).where(NotificationEntity.user_id == user_id)
        if notification_id:
            stmt = stmt.where(NotificationEntity.id == notification_id)
        await self.db_session.execute(stmt.values(read=True).execution_options(synchronize_session="fetch"))

    async def clear(self, user_id: UUID) -> None:
        await self.db_session.execute(
            delete(NotificationEntity)
            .where(NotificationEntity.user_id == user_id)
            .execution_options(synchronize_session="fetch")
        )
