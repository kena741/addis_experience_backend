from uuid import UUID

from fastapi import APIRouter, status

from app.api.v1.dependency import AdminUser, BookingRepo, CouponRepo, CurrentUser, ExperienceRepo
from app.core.domain.commons.exceptions import NotFoundError
from app.core.services.coupon_services import coupon_services as coupon_svc
from app.core.services.coupon_services.schemas import (
    CouponAdminOutputSchema,
    CouponCreateSchema,
    CouponOutputSchema,
    CouponQuoteSchema,
    CouponUpdateSchema,
    CouponValidateSchema,
)

coupon_router = APIRouter(prefix="/coupons", tags=["coupons"])


@coupon_router.get("", response_model=list[CouponOutputSchema])
async def list_coupons(_: CurrentUser, repo: CouponRepo):
    return [c for c in await repo.list(active_only=True) if c.is_usable_now()]


@coupon_router.post("/validate", response_model=CouponQuoteSchema)
async def validate_coupon(
    data: CouponValidateSchema,
    user: CurrentUser,
    repo: CouponRepo,
    booking_repo: BookingRepo,
    experience_repo: ExperienceRepo,
):
    """Preview a coupon's discount before booking. The booking applies it for real."""
    experience = await experience_repo.get_by_id(data.experience_id)
    if not experience or not experience.is_active:
        raise NotFoundError("Experience not found")
    subtotal = experience.final_price * data.quantity
    coupon, discount = await coupon_svc.resolve_discount(
        repo, booking_repo, code=data.code, customer_id=user.id, experience=experience, subtotal=subtotal
    )
    return CouponQuoteSchema(
        code=coupon.code,
        title=coupon.title,
        percent=coupon.percent,
        subtotal=subtotal,
        discount=discount,
        total=subtotal - discount,
    )


@coupon_router.get("/all", response_model=list[CouponAdminOutputSchema])
async def list_all_coupons(_: AdminUser, repo: CouponRepo):
    return await repo.list(active_only=False)


@coupon_router.post("", response_model=CouponAdminOutputSchema, status_code=status.HTTP_201_CREATED)
async def create_coupon(data: CouponCreateSchema, _: AdminUser, repo: CouponRepo):
    return await coupon_svc.create_coupon(repo, data)


@coupon_router.patch("/{coupon_id}", response_model=CouponAdminOutputSchema)
async def update_coupon(coupon_id: UUID, data: CouponUpdateSchema, _: AdminUser, repo: CouponRepo):
    return await coupon_svc.update_coupon(repo, coupon_id, data)


@coupon_router.delete("/{coupon_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_coupon(coupon_id: UUID, _: AdminUser, repo: CouponRepo) -> None:
    await coupon_svc.delete_coupon(repo, coupon_id)
