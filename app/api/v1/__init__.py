from fastapi import APIRouter

from app.api.v1.routers import (
    admin_router,
    banner_router,
    booking_router,
    category_router,
    chat_router,
    coupon_router,
    experience_router,
    notification_router,
    provider_router,
    review_router,
    user_router,
    wallet_router,
)

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(user_router.user_router)
api_v1_router.include_router(category_router.category_router)
api_v1_router.include_router(provider_router.provider_router)
api_v1_router.include_router(experience_router.experience_router)
api_v1_router.include_router(booking_router.booking_router)
api_v1_router.include_router(review_router.review_router)
api_v1_router.include_router(coupon_router.coupon_router)
api_v1_router.include_router(wallet_router.wallet_router)
api_v1_router.include_router(chat_router.chat_router)
api_v1_router.include_router(notification_router.notification_router)
api_v1_router.include_router(banner_router.banner_router)
api_v1_router.include_router(admin_router.admin_router)
