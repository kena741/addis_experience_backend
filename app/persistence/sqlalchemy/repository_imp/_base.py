from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.domain.commons.entities import utcnow


class SessionRepository:
    """Repositories flush; the request-scoped session (get_db_router) commits."""

    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def _add(self, entity: Any) -> Any:
        self.db_session.add(entity)
        await self.db_session.flush()
        return entity

    async def _save(self, entity: Any) -> Any:
        if hasattr(entity, "updated_at"):
            entity.updated_at = utcnow()
        await self.db_session.flush()
        return entity

    async def _remove(self, entity: Any) -> None:
        await self.db_session.delete(entity)
        await self.db_session.flush()
