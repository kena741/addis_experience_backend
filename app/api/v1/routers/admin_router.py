from uuid import UUID

from fastapi import APIRouter, Query

from app.api.v1.dependency import (
    AdminUser,
    BookingRepo,
    BookingReposDep,
    CategoryRepo,
    ExperienceRepo,
    ProviderRepo,
    UserRepo,
    WalletRepo,
)
from app.api.v1.pagination import Limit, Offset
from app.core.domain.booking.entities import BookingStatus
from app.core.domain.user.entities import UserRole
from app.core.domain.user.exceptions import UserNotFoundError
from app.core.domain.wallet.entities import TxnDirection, TxnKind
from app.core.schemas.common import PageSchema
from app.core.services.admin_services import admin_services as admin_svc
from app.core.services.admin_services.schemas import AdminStatsSchema
from app.core.services.booking_services import booking_services as booking_svc
from app.core.services.booking_services.schemas import BookingCancelSchema, BookingOutputSchema
from app.core.services.experience_services import experience_services as experience_svc
from app.core.services.experience_services.schemas import ExperienceAdminUpdateSchema, ExperienceOutputSchema
from app.core.services.provider_services import provider_services as provider_svc
from app.core.services.provider_services.schemas import ProviderAdminUpdateSchema, ProviderOutputSchema
from app.core.services.user_services.schemas import AdminUserUpdateSchema, UserOutputSchema
from app.core.services.wallet_services import wallet_services as wallet_svc
from app.core.services.wallet_services.schemas import AdjustmentSchema, WalletOutputSchema

admin_router = APIRouter(prefix="/admin", tags=["admin"])


@admin_router.get("/stats", response_model=AdminStatsSchema)
async def stats(_: AdminUser, user_repo: UserRepo, provider_repo: ProviderRepo, booking_repo: BookingRepo):
    return await admin_svc.stats(user_repo, provider_repo, booking_repo)


@admin_router.get("/users", response_model=PageSchema[UserOutputSchema])
async def list_users(
    _: AdminUser, repo: UserRepo, role: UserRole | None = None, q: str | None = None, limit: Limit = 20, offset: Offset = 0
):
    items, total = await repo.list(role=role, q=q, limit=limit, offset=offset)
    return PageSchema(items=[UserOutputSchema.model_validate(u) for u in items], total=total, limit=limit, offset=offset)


@admin_router.patch("/users/{user_id}", response_model=UserOutputSchema)
async def update_user(user_id: UUID, data: AdminUserUpdateSchema, admin: AdminUser, repo: UserRepo):
    return await admin_svc.update_user(repo, admin, user_id, data)


@admin_router.get("/providers", response_model=PageSchema[ProviderOutputSchema])
async def list_providers(
    _: AdminUser,
    repo: ProviderRepo,
    q: str | None = None,
    verified: bool | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
):
    items, total = await repo.list(q=q, verified=verified, include_inactive=True, limit=limit, offset=offset)
    return PageSchema(
        items=[ProviderOutputSchema.model_validate(p) for p in items], total=total, limit=limit, offset=offset
    )


@admin_router.patch("/providers/{provider_id}", response_model=ProviderOutputSchema)
async def update_provider(provider_id: UUID, data: ProviderAdminUpdateSchema, _: AdminUser, repo: ProviderRepo):
    """Verify or suspend a host."""
    return await provider_svc.admin_update_provider(repo, provider_id, data)


@admin_router.patch("/experiences/{experience_id}", response_model=ExperienceOutputSchema)
async def update_experience(
    experience_id: UUID,
    data: ExperienceAdminUpdateSchema,
    _: AdminUser,
    repo: ExperienceRepo,
    provider_repo: ProviderRepo,
    category_repo: CategoryRepo,
):
    """Feature or hide an experience."""
    experience = await experience_svc.admin_update_experience(repo, experience_id, data)
    return (await experience_svc.to_outputs([experience], provider_repo, category_repo))[0]


@admin_router.get("/bookings", response_model=PageSchema[BookingOutputSchema])
async def list_bookings(
    admin: AdminUser,
    repos: BookingReposDep,
    status_: list[BookingStatus] | None = Query(default=None, alias="status"),
    provider_id: UUID | None = None,
    customer_id: UUID | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
):
    items, total = await repos.bookings.list(
        customer_id=customer_id, provider_id=provider_id, statuses=status_, limit=limit, offset=offset
    )
    return PageSchema(
        items=await booking_svc.to_outputs(repos, items, viewer=admin), total=total, limit=limit, offset=offset
    )


@admin_router.post("/bookings/{booking_id}/cancel", response_model=BookingOutputSchema)
async def cancel_booking(booking_id: UUID, data: BookingCancelSchema, admin: AdminUser, repos: BookingReposDep):
    booking = await booking_svc.cancel_as_admin(repos, booking_id, data.reason)
    return await booking_svc.to_output(repos, booking, viewer=admin)


@admin_router.post("/wallets/{user_id}/adjust", response_model=WalletOutputSchema)
async def adjust_wallet(user_id: UUID, data: AdjustmentSchema, _: AdminUser, repo: WalletRepo, user_repo: UserRepo):
    """Manual correction, recorded as an adjustment transaction."""
    if not await user_repo.find_by_id(user_id):
        raise UserNotFoundError()
    move = wallet_svc.credit if data.direction == TxnDirection.CREDIT else wallet_svc.debit
    await move(repo, user_id, data.amount, title=data.title, kind=TxnKind.ADJUSTMENT)
    return await wallet_svc.get_wallet(repo, user_id)
