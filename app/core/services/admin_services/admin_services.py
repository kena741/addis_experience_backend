from uuid import UUID

from app.core.domain.booking.protocols import BookingRepositoryInterface
from app.core.domain.commons.exceptions import ValidationError
from app.core.domain.provider.protocols import ProviderRepositoryInterface
from app.core.domain.user.entities import UserEntity
from app.core.domain.user.exceptions import UserNotFoundError
from app.core.domain.user.protocols import UserRepositoryInterface
from app.core.services.admin_services.schemas import AdminStatsSchema
from app.core.services.user_services.schemas import AdminUserUpdateSchema


async def stats(
    user_repo: UserRepositoryInterface,
    provider_repo: ProviderRepositoryInterface,
    booking_repo: BookingRepositoryInterface,
) -> AdminStatsSchema:
    booking_stats = await booking_repo.stats()
    _, providers_total = await provider_repo.list(q=None, verified=None, include_inactive=True, limit=1, offset=0)
    _, unverified = await provider_repo.list(q=None, verified=False, include_inactive=False, limit=1, offset=0)
    return AdminStatsSchema(
        users_by_role=await user_repo.count_by_role(),
        bookings_by_status=booking_stats["by_status"],
        collected=booking_stats["collected"],
        completed_value=booking_stats["completed_value"],
        providers_total=providers_total,
        providers_pending_verification=unverified,
    )


async def update_user(
    user_repo: UserRepositoryInterface, admin: UserEntity, user_id: UUID, data: AdminUserUpdateSchema
) -> UserEntity:
    user = await user_repo.find_by_id(user_id)
    if not user:
        raise UserNotFoundError()
    if user.id == admin.id:
        raise ValidationError("You cannot change your own role or status")
    for key, value in data.model_dump(exclude_none=True).items():
        setattr(user, key, value)
    return await user_repo.update(user)
