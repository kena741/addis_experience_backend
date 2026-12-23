from uuid import UUID

from app.core.domain.category.protocols import CategoryRepositoryInterface
from app.core.domain.commons.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.core.domain.experience.entities import ExperienceEntity
from app.core.domain.experience.protocols import ExperienceFilter, ExperienceRepositoryInterface
from app.core.domain.provider.entities import ProviderEntity
from app.core.domain.provider.protocols import ProviderRepositoryInterface
from app.core.domain.user.entities import UserEntity
from app.core.domain.user.protocols import FavouriteRepositoryInterface
from app.core.services.experience_services.schemas import (
    ExperienceAdminUpdateSchema,
    ExperienceCreateSchema,
    ExperienceOutputSchema,
    ExperienceUpdateSchema,
)
from app.core.services.provider_services.schemas import ProviderSummarySchema


async def to_outputs(
    experiences: list[ExperienceEntity],
    provider_repo: ProviderRepositoryInterface,
    category_repo: CategoryRepositoryInterface,
    favourite_repo: FavouriteRepositoryInterface | None = None,
    viewer: UserEntity | None = None,
) -> list[ExperienceOutputSchema]:
    providers = {p.id: p for p in await provider_repo.get_by_ids([e.provider_id for e in experiences])}
    categories = {c.id: c for c in await category_repo.list(active_only=False)}
    favourites: set[UUID] = set()
    if viewer and favourite_repo:
        favourites = set(await favourite_repo.list_experience_ids(viewer.id))
    outputs = []
    for e in experiences:
        out = ExperienceOutputSchema.model_validate(e)
        provider = providers.get(e.provider_id)
        out.provider = ProviderSummarySchema.model_validate(provider) if provider else None
        category = categories.get(e.category_id)
        out.category_name = category.name if category else None
        out.is_favourite = e.id in favourites
        outputs.append(out)
    return outputs


async def _validate_category(
    category_repo: CategoryRepositoryInterface, category_id: UUID, sub_category: str | None
) -> None:
    category = await category_repo.get_by_id(category_id)
    if not category or not category.is_active:
        raise ValidationError("Unknown category")
    if sub_category and category.sub_categories and sub_category not in category.sub_categories:
        raise ValidationError(f"'{sub_category}' is not a sub-category of {category.name}")


async def create_experience(
    repo: ExperienceRepositoryInterface,
    category_repo: CategoryRepositoryInterface,
    provider: ProviderEntity,
    data: ExperienceCreateSchema,
) -> ExperienceEntity:
    await _validate_category(category_repo, data.category_id, data.sub_category)
    return await repo.create(ExperienceEntity(provider_id=provider.id, **data.model_dump()))


async def get_visible_experience(
    repo: ExperienceRepositoryInterface,
    provider_repo: ProviderRepositoryInterface,
    experience_id: UUID,
    viewer: UserEntity | None,
) -> ExperienceEntity:
    experience = await repo.get_by_id(experience_id)
    if not experience:
        raise NotFoundError("Experience not found")
    if not experience.is_active:
        provider = await provider_repo.get_by_id(experience.provider_id)
        owner = viewer is not None and provider is not None and provider.user_id == viewer.id
        if not (owner or (viewer and viewer.is_admin)):
            raise NotFoundError("Experience not found")
    return experience


async def get_owned_experience(
    repo: ExperienceRepositoryInterface, provider: ProviderEntity, experience_id: UUID
) -> ExperienceEntity:
    experience = await repo.get_by_id(experience_id)
    if not experience:
        raise NotFoundError("Experience not found")
    if experience.provider_id != provider.id:
        raise ForbiddenError("This experience belongs to another provider")
    return experience


async def update_experience(
    repo: ExperienceRepositoryInterface,
    category_repo: CategoryRepositoryInterface,
    experience: ExperienceEntity,
    data: ExperienceUpdateSchema,
) -> ExperienceEntity:
    changes = data.model_dump(exclude_unset=True)
    nullable = {"sub_category", "duration_minutes", "location"}
    changes = {k: v for k, v in changes.items() if v is not None or k in nullable}
    if "category_id" in changes or "sub_category" in changes:
        await _validate_category(
            category_repo,
            changes.get("category_id", experience.category_id),
            changes.get("sub_category", experience.sub_category),
        )
    for key, value in changes.items():
        setattr(experience, key, value)
    return await repo.update(experience)


async def admin_update_experience(
    repo: ExperienceRepositoryInterface, experience_id: UUID, data: ExperienceAdminUpdateSchema
) -> ExperienceEntity:
    experience = await repo.get_by_id(experience_id)
    if not experience:
        raise NotFoundError("Experience not found")
    for key, value in data.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(experience, key, value)
    return await repo.update(experience)


async def search(
    repo: ExperienceRepositoryInterface, filters: ExperienceFilter, *, limit: int, offset: int
) -> tuple[list[ExperienceEntity], int]:
    if filters.min_price is not None and filters.max_price is not None and filters.min_price > filters.max_price:
        raise ValidationError("min_price cannot be greater than max_price")
    return await repo.search(filters, limit=limit, offset=offset)
