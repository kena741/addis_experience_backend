from __future__ import annotations

from typing import Generic, TypeVar
from uuid import UUID

from app.core.domain.review.entities import ReviewEntity

SessionType = TypeVar("SessionType")


class ReviewRepositoryInterface(Generic[SessionType]):
    async def create(self, review: ReviewEntity) -> ReviewEntity: ...
    async def list(
        self, *, experience_id: UUID | None = None, provider_id: UUID | None = None, limit: int, offset: int
    ) -> tuple[list[ReviewEntity], int]: ...
    async def aggregate_for_experience(self, experience_id: UUID) -> tuple[float, int]: ...
    async def aggregate_for_provider(self, provider_id: UUID) -> tuple[float, int]: ...
