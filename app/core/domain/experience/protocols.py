from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Generic, TypeVar
from uuid import UUID

from app.core.domain.experience.entities import ExperienceEntity, ExperienceSort

SessionType = TypeVar("SessionType")


@dataclass
class ExperienceFilter:
    q: str | None = None
    category_id: UUID | None = None
    sub_category: str | None = None
    provider_id: UUID | None = None
    featured: bool | None = None
    min_price: Decimal | None = None
    max_price: Decimal | None = None
    include_inactive: bool = False
    sort: ExperienceSort = ExperienceSort.RECOMMENDED


class ExperienceRepositoryInterface(Generic[SessionType]):
    async def create(self, experience: ExperienceEntity) -> ExperienceEntity: ...
    async def get_by_id(self, experience_id: UUID) -> ExperienceEntity | None: ...
    async def get_by_ids(self, experience_ids: list[UUID]) -> list[ExperienceEntity]: ...
    async def update(self, experience: ExperienceEntity) -> ExperienceEntity: ...
    async def delete(self, experience: ExperienceEntity) -> None: ...
    async def search(
        self, filters: ExperienceFilter, *, limit: int, offset: int
    ) -> tuple[list[ExperienceEntity], int]: ...
