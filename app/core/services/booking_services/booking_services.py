import secrets
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from app.config import MySettings
from app.core.domain.booking.entities import BookingEntity, BookingStatus, CancelledBy
from app.core.domain.booking.protocols import BookingRepositoryInterface
from app.core.domain.commons.entities import utcnow
from app.core.domain.commons.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationError
from app.core.domain.coupon.protocols import CouponRepositoryInterface
from app.core.domain.experience.protocols import ExperienceRepositoryInterface
from app.core.domain.notification.protocols import NotificationRepositoryInterface
from app.core.domain.provider.entities import ProviderEntity
from app.core.domain.provider.protocols import ProviderRepositoryInterface
from app.core.domain.user.entities import UserEntity
from app.core.domain.user.protocols import UserRepositoryInterface
from app.core.domain.wallet.entities import TxnKind
from app.core.domain.wallet.protocols import WalletRepositoryInterface
from app.core.services.booking_services.schemas import (
    BookingCreateSchema,
    BookingOutputSchema,
    BookingPaySchema,
    PartySchema,
    PaymentOption,
)
from app.core.services.coupon_services.coupon_services import resolve_discount
from app.core.services.notification_services.notification_services import notify
from app.core.services.wallet_services import wallet_services as wallet_svc

_CENT = Decimal("0.01")
_PAYABLE = {BookingStatus.PENDING, BookingStatus.ACCEPTED, BookingStatus.ON_GOING}


@dataclass
class BookingRepos:
    bookings: BookingRepositoryInterface
    experiences: ExperienceRepositoryInterface
    providers: ProviderRepositoryInterface
    users: UserRepositoryInterface
    coupons: CouponRepositoryInterface
    wallets: WalletRepositoryInterface
    notifications: NotificationRepositoryInterface


# ---- output ----
async def to_outputs(
    repos: BookingRepos, bookings: list[BookingEntity], *, viewer: UserEntity
) -> list[BookingOutputSchema]:
    experiences = {e.id: e for e in await repos.experiences.get_by_ids([b.experience_id for b in bookings])}
    providers = {p.id: p for p in await repos.providers.get_by_ids([b.provider_id for b in bookings])}
    customers = {u.id: u for u in await repos.users.find_by_ids([b.customer_id for b in bookings])}
    outputs = []
    for b in bookings:
        out = BookingOutputSchema.model_validate(b)
        experience = experiences.get(b.experience_id)
        out.experience_image = experience.images[0] if experience and experience.images else None
        provider = providers.get(b.provider_id)
        if provider:
            out.provider = PartySchema(id=provider.id, name=provider.name, phone=provider.phone, image_url=provider.logo_url)
        customer = customers.get(b.customer_id)
        if customer:
            out.customer = PartySchema(
                id=customer.id, name=customer.full_name, phone=customer.phone, image_url=customer.avatar_url
            )
        # Only the customer holds the start code; they give it to the host on arrival.
        out.start_otp = b.start_otp if viewer.id == b.customer_id else None
        outputs.append(out)
    return outputs


async def to_output(repos: BookingRepos, booking: BookingEntity, *, viewer: UserEntity) -> BookingOutputSchema:
    return (await to_outputs(repos, [booking], viewer=viewer))[0]


# ---- access ----
async def _load(repos: BookingRepos, booking_id: UUID, *, lock: bool = False) -> BookingEntity:
    booking = await repos.bookings.get_by_id(booking_id, for_update=lock)
    if not booking:
        raise NotFoundError("Booking not found")
    return booking


async def get_booking_for(repos: BookingRepos, booking_id: UUID, user: UserEntity) -> BookingEntity:
    booking = await _load(repos, booking_id)
    if user.is_admin or booking.customer_id == user.id:
        return booking
    provider = await repos.providers.get_by_user_id(user.id)
    if provider and provider.id == booking.provider_id:
        return booking
    raise NotFoundError("Booking not found")


def _own_as_customer(booking: BookingEntity, user: UserEntity) -> None:
    if booking.customer_id != user.id:
        raise NotFoundError("Booking not found")


def _own_as_provider(booking: BookingEntity, provider: ProviderEntity) -> None:
    if booking.provider_id != provider.id:
        raise NotFoundError("Booking not found")


def _require(booking: BookingEntity, *allowed: BookingStatus) -> None:
    if booking.status not in allowed:
        raise ConflictError(f"Booking is {booking.status.value.replace('_', ' ')}")


async def _provider_user_id(repos: BookingRepos, booking: BookingEntity) -> UUID | None:
    provider = await repos.providers.get_by_id(booking.provider_id)
    return provider.user_id if provider else None


# ---- customer ----
async def create_booking(repos: BookingRepos, customer: UserEntity, data: BookingCreateSchema) -> BookingEntity:
    experience = await repos.experiences.get_by_id(data.experience_id)
    if not experience or not experience.is_active:
        raise NotFoundError("Experience not found")
    provider = await repos.providers.get_by_id(experience.provider_id)
    if not provider or not provider.is_active:
        raise ValidationError("This host is not taking bookings")
    if provider.user_id == customer.id:
        raise ValidationError("You cannot book your own experience")
    if data.scheduled_date < date.today():
        raise ValidationError("Choose today or a later date")
    if data.quantity > experience.max_quantity:
        raise ValidationError(f"At most {experience.max_quantity} people per booking")
    if experience.time_slots and data.time_slot not in experience.time_slots:
        raise ValidationError("Choose one of the available times")

    unit_price = experience.final_price
    subtotal = (unit_price * data.quantity).quantize(_CENT)
    coupon_code, discount = None, Decimal("0")
    if data.coupon_code:
        coupon, discount = await resolve_discount(
            repos.coupons,
            repos.bookings,
            code=data.coupon_code,
            customer_id=customer.id,
            experience=experience,
            subtotal=subtotal,
            lock=True,
        )
        coupon.used_count += 1
        await repos.coupons.update(coupon)
        coupon_code = coupon.code

    booking = await repos.bookings.create(
        BookingEntity(
            code=f"AE-{secrets.token_hex(4).upper()}",
            customer_id=customer.id,
            provider_id=provider.id,
            experience_id=experience.id,
            experience_name=experience.name,
            scheduled_date=data.scheduled_date,
            time_slot=data.time_slot,
            address=data.address.strip(),
            description=data.description.strip(),
            quantity=data.quantity,
            unit_price=unit_price,
            subtotal=subtotal,
            coupon_code=coupon_code,
            coupon_discount=discount,
            total=(subtotal - discount).quantize(_CENT),
            prepay_percent=experience.prepay_percent,
            start_otp=f"{secrets.randbelow(10000):04d}",
        )
    )
    await notify(
        repos.notifications,
        provider.user_id,
        "New booking request",
        f"{customer.full_name} booked {experience.name} for {data.scheduled_date:%d %b} at {data.time_slot}.",
        kind="booking",
        data={"booking_id": str(booking.id)},
    )
    return booking


async def pay_booking(repos: BookingRepos, customer: UserEntity, booking_id: UUID, data: BookingPaySchema) -> BookingEntity:
    booking = await _load(repos, booking_id, lock=True)
    _own_as_customer(booking, customer)
    _require(booking, *_PAYABLE)
    if booking.remaining_amount <= 0:
        raise ConflictError("This booking is already paid")
    if data.option == PaymentOption.DEPOSIT:
        if booking.prepay_percent <= 0:
            raise ValidationError("This experience does not take a deposit; pay in full")
        if booking.paid_amount > 0:
            raise ConflictError("The deposit is already paid")
        amount = booking.deposit_amount
    else:
        amount = booking.remaining_amount

    await wallet_svc.debit(
        repos.wallets,
        customer.id,
        amount,
        title=f"Payment for {booking.experience_name} ({booking.code})",
        kind=TxnKind.BOOKING_PAYMENT,
        booking_id=booking.id,
    )
    booking.paid_amount = (booking.paid_amount + amount).quantize(_CENT)
    return await repos.bookings.update(booking)


async def _refund(repos: BookingRepos, booking: BookingEntity) -> None:
    if booking.paid_amount > 0:
        await wallet_svc.credit(
            repos.wallets,
            booking.customer_id,
            booking.paid_amount,
            title=f"Refund {booking.code}",
            kind=TxnKind.REFUND,
            booking_id=booking.id,
        )


async def _cancel(repos: BookingRepos, booking: BookingEntity, by: CancelledBy, reason: str | None) -> BookingEntity:
    await _refund(repos, booking)
    if booking.coupon_code:
        coupon = await repos.coupons.get_by_code(booking.coupon_code, for_update=True)
        if coupon and coupon.used_count > 0:
            coupon.used_count -= 1
            await repos.coupons.update(coupon)
    booking.status = BookingStatus.CANCELLED
    booking.cancelled_by = by
    booking.cancel_reason = reason
    booking.cancelled_at = utcnow()
    return await repos.bookings.update(booking)


async def cancel_as_customer(
    repos: BookingRepos, customer: UserEntity, booking_id: UUID, reason: str | None
) -> BookingEntity:
    booking = await _load(repos, booking_id, lock=True)
    _own_as_customer(booking, customer)
    _require(booking, BookingStatus.PENDING, BookingStatus.ACCEPTED)
    booking = await _cancel(repos, booking, CancelledBy.CUSTOMER, reason)
    provider_user = await _provider_user_id(repos, booking)
    if provider_user:
        await notify(
            repos.notifications,
            provider_user,
            "Booking cancelled",
            f"{customer.full_name} cancelled booking {booking.code}.",
            kind="booking",
            data={"booking_id": str(booking.id)},
        )
    return booking


async def cancel_as_admin(repos: BookingRepos, booking_id: UUID, reason: str | None) -> BookingEntity:
    booking = await _load(repos, booking_id, lock=True)
    _require(booking, *_PAYABLE)
    booking = await _cancel(repos, booking, CancelledBy.ADMIN, reason)
    await notify(
        repos.notifications,
        booking.customer_id,
        "Booking cancelled",
        f"Booking {booking.code} was cancelled by Addis Experience. Any payment was refunded to your wallet.",
        kind="booking",
        data={"booking_id": str(booking.id)},
    )
    return booking


# ---- provider ----
async def accept(repos: BookingRepos, provider: ProviderEntity, booking_id: UUID) -> BookingEntity:
    booking = await _load(repos, booking_id, lock=True)
    _own_as_provider(booking, provider)
    _require(booking, BookingStatus.PENDING)
    booking.status = BookingStatus.ACCEPTED
    booking.accepted_at = utcnow()
    booking = await repos.bookings.update(booking)
    await notify(
        repos.notifications,
        booking.customer_id,
        "Booking accepted",
        f"{provider.name} accepted your booking {booking.code}.",
        kind="booking",
        data={"booking_id": str(booking.id)},
    )
    return booking


async def reject(repos: BookingRepos, provider: ProviderEntity, booking_id: UUID, reason: str | None) -> BookingEntity:
    booking = await _load(repos, booking_id, lock=True)
    _own_as_provider(booking, provider)
    _require(booking, BookingStatus.PENDING, BookingStatus.ACCEPTED)
    booking = await _cancel(repos, booking, CancelledBy.PROVIDER, reason)
    await notify(
        repos.notifications,
        booking.customer_id,
        "Booking declined",
        f"{provider.name} could not take booking {booking.code}. Any payment was refunded to your wallet.",
        kind="booking",
        data={"booking_id": str(booking.id)},
    )
    return booking


async def start(repos: BookingRepos, provider: ProviderEntity, booking_id: UUID, otp: str) -> BookingEntity:
    booking = await _load(repos, booking_id, lock=True)
    _own_as_provider(booking, provider)
    _require(booking, BookingStatus.ACCEPTED)
    if not secrets.compare_digest(otp.strip(), booking.start_otp):
        raise ValidationError("The start code is incorrect")
    booking.status = BookingStatus.ON_GOING
    booking.started_at = utcnow()
    return await repos.bookings.update(booking)


async def complete(repos: BookingRepos, provider: ProviderEntity, booking_id: UUID) -> BookingEntity:
    booking = await _load(repos, booking_id, lock=True)
    _own_as_provider(booking, provider)
    _require(booking, BookingStatus.ON_GOING)
    booking.status = BookingStatus.COMPLETED
    booking.completed_at = utcnow()

    # Pay the host what was collected through the app, minus the platform commission.
    commission = Decimal(str(MySettings.PLATFORM_COMMISSION_PERCENT)) / Decimal(100)
    payout = (booking.paid_amount * (Decimal(1) - commission)).quantize(_CENT)
    if payout > 0:
        await wallet_svc.credit(
            repos.wallets,
            provider.user_id,
            payout,
            title=f"Payout for {booking.experience_name} ({booking.code})",
            kind=TxnKind.PAYOUT,
            booking_id=booking.id,
        )
    booking.provider_paid_out = payout
    booking = await repos.bookings.update(booking)

    provider.completed_jobs += 1
    await repos.providers.update(provider)
    await notify(
        repos.notifications,
        booking.customer_id,
        "Booking completed",
        f"How was {booking.experience_name}? Rate your experience.",
        kind="review_request",
        data={"booking_id": str(booking.id)},
    )
    return booking
