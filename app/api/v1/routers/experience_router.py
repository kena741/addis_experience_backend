from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, status

from app.api.v1.dependency import (
    CategoryRepo,
    CurrentProvider,
    ExperienceRepo,
    FavouriteRepo,
    OptionalUser,
    ProviderRepo,
    ReviewRepo,
    UserRepo,
)
from app.api.v1.pagination import Limit, Offset
from app.core.domain.experience.entities import ExperienceSort
from app.core.domain.experience.protocols import ExperienceFilter
from app.core.schemas.common import PageSchema
from app.core.services.experience_services import experience_services as experience_svc
from app.core.services.experience_services.schemas import (
    ExperienceCreateSchema,
    ExperienceOutputSchema,
    ExperienceUpdateSchema,
)
from app.core.services.review_services import review_services as review_svc
from app.core.services.review_services.schemas import ReviewOutputSchema

experience_router = APIRouter(prefix="/experiences", tags=["experiences"])


@experience_router.get("", response_model=PageSchema[ExperienceOutputSchema])
async def search_experiences(
    repo: ExperienceRepo,
    provider_repo: ProviderRepo,
    category_repo: CategoryRepo,
    favourite_repo: FavouriteRepo,
    viewer: OptionalUser,
    q: str | None = None,
    category_id: UUID | None = None,
    sub_category: str | None = None,
    provider_id: UUID | None = None,
    featured: bool | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    sort: ExperienceSort = ExperienceSort.RECOMMENDED,
    limit: Limit = 20,
    offset: Offset = 0,
):
    filters = ExperienceFilter(
        q=q.strip() if q else None,
        category_id=category_id,
        sub_category=sub_category,
        provider_id=provider_id,
        featured=featured,
        min_price=min_price,
        max_price=max_price,
        sort=sort,
    )
    items, total = await experience_svc.search(repo, filters, limit=limit, offset=offset)
    outputs = await experience_svc.to_outputs(items, provider_repo, category_repo, favourite_repo, viewer)
    return PageSchema(items=outputs, total=total, limit=limit, offset=offset)


@experience_router.post("", response_model=ExperienceOutputSchema, status_code=status.HTTP_201_CREATED)
async def create_experience(
    data: ExperienceCreateSchema,
    provider: CurrentProvider,
    repo: ExperienceRepo,
    provider_repo: ProviderRepo,
    category_repo: CategoryRepo,
):
    experience = await experience_svc.create_experience(repo, category_repo, provider, data)
    return (await experience_svc.to_outputs([experience], provider_repo, category_repo))[0]


@experience_router.get("/{experience_id}", response_model=ExperienceOutputSchema)
async def get_experience(
    experience_id: UUID,
    repo: ExperienceRepo,
    provider_repo: ProviderRepo,
    category_repo: CategoryRepo,
    favourite_repo: FavouriteRepo,
    viewer: OptionalUser,
):
    experience = await experience_svc.get_visible_experience(repo, provider_repo, experience_id, viewer)
    return (await experience_svc.to_outputs([experience], provider_repo, category_repo, favourite_repo, viewer))[0]


@experience_router.patch("/{experience_id}", response_model=ExperienceOutputSchema)
async def update_experience(
    experience_id: UUID,
    data: ExperienceUpdateSchema,
    provider: CurrentProvider,
    repo: ExperienceRepo,
    provider_repo: ProviderRepo,
    category_repo: CategoryRepo,
):
    experience = await experience_svc.get_owned_experience(repo, provider, experience_id)
    experience = await experience_svc.update_experience(repo, category_repo, experience, data)
    return (await experience_svc.to_outputs([experience], provider_repo, category_repo))[0]


@experience_router.delete("/{experience_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_experience(experience_id: UUID, provider: CurrentProvider, repo: ExperienceRepo) -> None:
    """Hides the experience. Past bookings keep pointing at it."""
    experience = await experience_svc.get_owned_experience(repo, provider, experience_id)
    experience.is_active = False
    await repo.update(experience)


@experience_router.get("/{experience_id}/reviews", response_model=PageSchema[ReviewOutputSchema])
async def experience_reviews(
    experience_id: UUID, repo: ReviewRepo, user_repo: UserRepo, limit: Limit = 20, offset: Offset = 0
):
    items, total = await repo.list(experience_id=experience_id, limit=limit, offset=offset)
    return PageSchema(items=await review_svc.to_outputs(user_repo, items), total=total, limit=limit, offset=offset)
