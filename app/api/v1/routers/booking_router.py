from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.v1.dependency import BookingReposDep, CurrentProvider, CurrentUser
from app.api.v1.pagination import Limit, Offset
from app.core.domain.booking.entities import BookingStatus
from app.core.schemas.common import PageSchema
from app.core.services.booking_services import booking_services as booking_svc
from app.core.services.booking_services.schemas import (
    BookingCancelSchema,
    BookingCreateSchema,
    BookingOutputSchema,
    BookingPaySchema,
    BookingStartSchema,
)

booking_router = APIRouter(prefix="/bookings", tags=["bookings"])


@booking_router.post("", response_model=BookingOutputSchema, status_code=status.HTTP_201_CREATED)
async def create_booking(data: BookingCreateSchema, user: CurrentUser, repos: BookingReposDep):
    booking = await booking_svc.create_booking(repos, user, data)
    return await booking_svc.to_output(repos, booking, viewer=user)


@booking_router.get("", response_model=PageSchema[BookingOutputSchema])
async def my_bookings(
    user: CurrentUser,
    repos: BookingReposDep,
    status_: list[BookingStatus] | None = Query(default=None, alias="status"),
    limit: Limit = 20,
    offset: Offset = 0,
):
    """Bookings the signed-in user made as a customer. Hosts use GET /providers/me/bookings."""
    items, total = await repos.bookings.list(customer_id=user.id, statuses=status_, limit=limit, offset=offset)
    return PageSchema(
        items=await booking_svc.to_outputs(repos, items, viewer=user), total=total, limit=limit, offset=offset
    )


@booking_router.get("/{booking_id}", response_model=BookingOutputSchema)
async def get_booking(booking_id: UUID, user: CurrentUser, repos: BookingReposDep):
    booking = await booking_svc.get_booking_for(repos, booking_id, user)
    return await booking_svc.to_output(repos, booking, viewer=user)


# ---- customer actions ----
@booking_router.post("/{booking_id}/pay", response_model=BookingOutputSchema)
async def pay_booking(booking_id: UUID, data: BookingPaySchema, user: CurrentUser, repos: BookingReposDep):
    booking = await booking_svc.pay_booking(repos, user, booking_id, data)
    return await booking_svc.to_output(repos, booking, viewer=user)


@booking_router.post("/{booking_id}/cancel", response_model=BookingOutputSchema)
async def cancel_booking(booking_id: UUID, data: BookingCancelSchema, user: CurrentUser, repos: BookingReposDep):
    booking = await booking_svc.cancel_as_customer(repos, user, booking_id, data.reason)
    return await booking_svc.to_output(repos, booking, viewer=user)


# ---- host actions ----
@booking_router.post("/{booking_id}/accept", response_model=BookingOutputSchema)
async def accept_booking(booking_id: UUID, provider: CurrentProvider, user: CurrentUser, repos: BookingReposDep):
    booking = await booking_svc.accept(repos, provider, booking_id)
    return await booking_svc.to_output(repos, booking, viewer=user)


@booking_router.post("/{booking_id}/reject", response_model=BookingOutputSchema)
async def reject_booking(
    booking_id: UUID, data: BookingCancelSchema, provider: CurrentProvider, user: CurrentUser, repos: BookingReposDep
):
    booking = await booking_svc.reject(repos, provider, booking_id, data.reason)
    return await booking_svc.to_output(repos, booking, viewer=user)


@booking_router.post("/{booking_id}/start", response_model=BookingOutputSchema)
async def start_booking(
    booking_id: UUID, data: BookingStartSchema, provider: CurrentProvider, user: CurrentUser, repos: BookingReposDep
):
    """The host enters the code the customer shows them on arrival."""
    booking = await booking_svc.start(repos, provider, booking_id, data.otp)
    return await booking_svc.to_output(repos, booking, viewer=user)


@booking_router.post("/{booking_id}/complete", response_model=BookingOutputSchema)
async def complete_booking(booking_id: UUID, provider: CurrentProvider, user: CurrentUser, repos: BookingReposDep):
    booking = await booking_svc.complete(repos, provider, booking_id)
    return await booking_svc.to_output(repos, booking, viewer=user)
