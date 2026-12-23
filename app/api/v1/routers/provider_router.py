from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.v1.dependency import (
    BookingReposDep,
    CategoryRepo,
    CurrentProvider,
    CurrentUser,
    ExperienceRepo,
    FavouriteRepo,
    ProviderRepo,
    ReviewRepo,
    UserRepo,
)
from app.api.v1.pagination import Limit, Offset
from app.core.domain.booking.entities import BookingStatus
from app.core.domain.experience.protocols import ExperienceFilter
from app.core.schemas.common import PageSchema
from app.core.services.booking_services import booking_services as booking_svc
from app.core.services.booking_services.schemas import BookingOutputSchema
from app.core.services.experience_services import experience_services as experience_svc
from app.core.services.experience_services.schemas import ExperienceOutputSchema
from app.core.services.provider_services import provider_services as provider_svc
from app.core.services.provider_services.schemas import (
    ProviderCreateSchema,
    ProviderOutputSchema,
    ProviderUpdateSchema,
)
from app.core.services.review_services import review_services as review_svc
from app.core.services.review_services.schemas import ReviewOutputSchema

provider_router = APIRouter(prefix="/providers", tags=["providers"])


@provider_router.get("", response_model=PageSchema[ProviderOutputSchema])
async def list_providers(repo: ProviderRepo, q: str | None = None, limit: Limit = 20, offset: Offset = 0):
    items, total = await repo.list(q=q, verified=None, include_inactive=False, limit=limit, offset=offset)
    return PageSchema(items=[ProviderOutputSchema.model_validate(p) for p in items], total=total, limit=limit, offset=offset)


@provider_router.post("", response_model=ProviderOutputSchema, status_code=status.HTTP_201_CREATED)
async def become_provider(data: ProviderCreateSchema, user: CurrentUser, repo: ProviderRepo, user_repo: UserRepo):
    return await provider_svc.become_provider(repo, user_repo, user, data)


# ---- the signed-in host ----
@provider_router.get("/me", response_model=ProviderOutputSchema)
async def get_my_provider(provider: CurrentProvider):
    return provider


@provider_router.patch("/me", response_model=ProviderOutputSchema)
async def update_my_provider(data: ProviderUpdateSchema, provider: CurrentProvider, repo: ProviderRepo):
    return await provider_svc.update_provider(repo, provider, data)


@provider_router.get("/me/experiences", response_model=PageSchema[ExperienceOutputSchema])
async def my_experiences(
    provider: CurrentProvider,
    repo: ExperienceRepo,
    provider_repo: ProviderRepo,
    category_repo: CategoryRepo,
    limit: Limit = 50,
    offset: Offset = 0,
):
    items, total = await repo.search(
        ExperienceFilter(provider_id=provider.id, include_inactive=True), limit=limit, offset=offset
    )
    outputs = await experience_svc.to_outputs(items, provider_repo, category_repo)
    return PageSchema(items=outputs, total=total, limit=limit, offset=offset)


@provider_router.get("/me/bookings", response_model=PageSchema[BookingOutputSchema])
async def my_provider_bookings(
    provider: CurrentProvider,
    user: CurrentUser,
    repos: BookingReposDep,
    status_: list[BookingStatus] | None = Query(default=None, alias="status"),
    limit: Limit = 20,
    offset: Offset = 0,
):
    items, total = await repos.bookings.list(provider_id=provider.id, statuses=status_, limit=limit, offset=offset)
    outputs = await booking_svc.to_outputs(repos, items, viewer=user)
    return PageSchema(items=outputs, total=total, limit=limit, offset=offset)


# ---- public profile ----
@provider_router.get("/{provider_id}", response_model=ProviderOutputSchema)
async def get_provider(provider_id: UUID, repo: ProviderRepo):
    return await provider_svc.get_provider(repo, provider_id)


@provider_router.get("/{provider_id}/experiences", response_model=PageSchema[ExperienceOutputSchema])
async def provider_experiences(
    provider_id: UUID,
    repo: ExperienceRepo,
    provider_repo: ProviderRepo,
    category_repo: CategoryRepo,
    favourite_repo: FavouriteRepo,
    limit: Limit = 20,
    offset: Offset = 0,
):
    await provider_svc.get_provider(provider_repo, provider_id)
    items, total = await repo.search(ExperienceFilter(provider_id=provider_id), limit=limit, offset=offset)
    outputs = await experience_svc.to_outputs(items, provider_repo, category_repo, favourite_repo)
    return PageSchema(items=outputs, total=total, limit=limit, offset=offset)


@provider_router.get("/{provider_id}/reviews", response_model=PageSchema[ReviewOutputSchema])
async def provider_reviews(
    provider_id: UUID, repo: ReviewRepo, user_repo: UserRepo, limit: Limit = 20, offset: Offset = 0
):
    items, total = await repo.list(provider_id=provider_id, limit=limit, offset=offset)
    return PageSchema(items=await review_svc.to_outputs(user_repo, items), total=total, limit=limit, offset=offset)
