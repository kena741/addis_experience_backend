from decimal import Decimal
from uuid import UUID

from app.core.domain.booking.protocols import BookingRepositoryInterface
from app.core.domain.commons.exceptions import ConflictError, NotFoundError, ValidationError
from app.core.domain.coupon.entities import CouponEntity
from app.core.domain.coupon.protocols import CouponRepositoryInterface
from app.core.domain.experience.entities import ExperienceEntity
from app.core.services.coupon_services.schemas import CouponCreateSchema, CouponUpdateSchema

_CENT = Decimal("0.01")


async def create_coupon(repo: CouponRepositoryInterface, data: CouponCreateSchema) -> CouponEntity:
    code = data.code.strip().upper()
    if await repo.get_by_code(code):
        raise ConflictError("A coupon with this code already exists")
    return await repo.create(CouponEntity(**data.model_dump(exclude={"code"}), code=code))


async def _get(repo: CouponRepositoryInterface, coupon_id: UUID) -> CouponEntity:
    coupon = await repo.get_by_id(coupon_id)
    if not coupon:
        raise NotFoundError("Coupon not found")
    return coupon


async def update_coupon(repo: CouponRepositoryInterface, coupon_id: UUID, data: CouponUpdateSchema) -> CouponEntity:
    coupon = await _get(repo, coupon_id)
    nullable = {"max_discount", "min_order", "category_id", "expires_at", "max_uses"}
    for key, value in data.model_dump(exclude_unset=True).items():
        if value is None and key not in nullable:
            continue
        setattr(coupon, key, value)
    return await repo.update(coupon)


async def delete_coupon(repo: CouponRepositoryInterface, coupon_id: UUID) -> None:
    coupon = await _get(repo, coupon_id)
    if coupon.used_count:
        coupon.is_active = False  # keep history for bookings that used it
        await repo.update(coupon)
    else:
        await repo.delete(coupon)


async def resolve_discount(
    coupon_repo: CouponRepositoryInterface,
    booking_repo: BookingRepositoryInterface,
    *,
    code: str,
    customer_id: UUID,
    experience: ExperienceEntity,
    subtotal: Decimal,
    lock: bool = False,
) -> tuple[CouponEntity, Decimal]:
    coupon = await coupon_repo.get_by_code(code, for_update=lock)
    if not coupon or not coupon.is_usable_now():
        raise ValidationError("This coupon is invalid or has expired")
    if coupon.category_id and coupon.category_id != experience.category_id:
        raise ValidationError("This coupon does not apply to this experience")
    if coupon.min_order is not None and subtotal < coupon.min_order:
        raise ValidationError(f"This coupon needs an order of at least {coupon.min_order} ETB")
    if await booking_repo.count_coupon_uses(customer_id, coupon.code) >= coupon.per_user_limit:
        raise ValidationError("You have already used this coupon")
    discount = (subtotal * coupon.percent / Decimal(100)).quantize(_CENT)
    if coupon.max_discount is not None:
        discount = min(discount, coupon.max_discount)
    return coupon, min(discount, subtotal)
