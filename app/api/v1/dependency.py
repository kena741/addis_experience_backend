from typing import Annotated
from uuid import UUID

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.domain.commons.exceptions import ForbiddenError, NotFoundError
from app.core.domain.provider.entities import ProviderEntity
from app.core.domain.user.entities import UserEntity, UserRole
from app.core.domain.user.exceptions import InactiveUserError, UserNotFoundError
from app.core.security.auth_exceptions import InvalidTokenError
from app.core.security.jwt import decode_token, oauth2_scheme
from app.core.services.booking_services.booking_services import BookingRepos
from app.core.services.chat_services.chat_services import ChatRepos
from app.persistence.sqlalchemy.dependencies import get_db_router
from app.persistence.sqlalchemy.repository_imp.banner_repository import BannerRepositoryImp
from app.persistence.sqlalchemy.repository_imp.booking_repository import BookingRepositoryImp
from app.persistence.sqlalchemy.repository_imp.category_repository import CategoryRepositoryImp
from app.persistence.sqlalchemy.repository_imp.chat_repository import ChatRepositoryImp
from app.persistence.sqlalchemy.repository_imp.coupon_repository import CouponRepositoryImp
from app.persistence.sqlalchemy.repository_imp.experience_repository import ExperienceRepositoryImp
from app.persistence.sqlalchemy.repository_imp.notification_repository import NotificationRepositoryImp
from app.persistence.sqlalchemy.repository_imp.provider_repository import ProviderRepositoryImp
from app.persistence.sqlalchemy.repository_imp.review_repository import ReviewRepositoryImp
from app.persistence.sqlalchemy.repository_imp.user_repository import (
    AddressRepositoryImp,
    FavouriteRepositoryImp,
    UserRepositoryImp,
)
from app.persistence.sqlalchemy.repository_imp.wallet_repository import WalletRepositoryImp

Session = Annotated[AsyncSession, Depends(get_db_router)]


# ---- repositories (all share the request's session, so one request = one transaction) ----
def get_user_repository(db: Session) -> UserRepositoryImp:
    return UserRepositoryImp(db)


def get_address_repository(db: Session) -> AddressRepositoryImp:
    return AddressRepositoryImp(db)


def get_favourite_repository(db: Session) -> FavouriteRepositoryImp:
    return FavouriteRepositoryImp(db)


def get_provider_repository(db: Session) -> ProviderRepositoryImp:
    return ProviderRepositoryImp(db)


def get_category_repository(db: Session) -> CategoryRepositoryImp:
    return CategoryRepositoryImp(db)


def get_experience_repository(db: Session) -> ExperienceRepositoryImp:
    return ExperienceRepositoryImp(db)


def get_booking_repository(db: Session) -> BookingRepositoryImp:
    return BookingRepositoryImp(db)


def get_review_repository(db: Session) -> ReviewRepositoryImp:
    return ReviewRepositoryImp(db)


def get_coupon_repository(db: Session) -> CouponRepositoryImp:
    return CouponRepositoryImp(db)


def get_wallet_repository(db: Session) -> WalletRepositoryImp:
    return WalletRepositoryImp(db)


def get_chat_repository(db: Session) -> ChatRepositoryImp:
    return ChatRepositoryImp(db)


def get_notification_repository(db: Session) -> NotificationRepositoryImp:
    return NotificationRepositoryImp(db)


def get_banner_repository(db: Session) -> BannerRepositoryImp:
    return BannerRepositoryImp(db)


UserRepo = Annotated[UserRepositoryImp, Depends(get_user_repository)]
AddressRepo = Annotated[AddressRepositoryImp, Depends(get_address_repository)]
FavouriteRepo = Annotated[FavouriteRepositoryImp, Depends(get_favourite_repository)]
ProviderRepo = Annotated[ProviderRepositoryImp, Depends(get_provider_repository)]
CategoryRepo = Annotated[CategoryRepositoryImp, Depends(get_category_repository)]
ExperienceRepo = Annotated[ExperienceRepositoryImp, Depends(get_experience_repository)]
BookingRepo = Annotated[BookingRepositoryImp, Depends(get_booking_repository)]
ReviewRepo = Annotated[ReviewRepositoryImp, Depends(get_review_repository)]
CouponRepo = Annotated[CouponRepositoryImp, Depends(get_coupon_repository)]
WalletRepo = Annotated[WalletRepositoryImp, Depends(get_wallet_repository)]
ChatRepo = Annotated[ChatRepositoryImp, Depends(get_chat_repository)]
NotificationRepo = Annotated[NotificationRepositoryImp, Depends(get_notification_repository)]
BannerRepo = Annotated[BannerRepositoryImp, Depends(get_banner_repository)]


def get_booking_repos(
    bookings: BookingRepo,
    experiences: ExperienceRepo,
    providers: ProviderRepo,
    users: UserRepo,
    coupons: CouponRepo,
    wallets: WalletRepo,
    notifications: NotificationRepo,
) -> BookingRepos:
    return BookingRepos(bookings, experiences, providers, users, coupons, wallets, notifications)


def get_chat_repos(
    chats: ChatRepo, users: UserRepo, providers: ProviderRepo, experiences: ExperienceRepo, bookings: BookingRepo
) -> ChatRepos:
    return ChatRepos(chats, users, providers, experiences, bookings)


BookingReposDep = Annotated[BookingRepos, Depends(get_booking_repos)]
ChatReposDep = Annotated[ChatRepos, Depends(get_chat_repos)]


# ---- auth ----
async def _user_from_token(token: str, user_repo: UserRepositoryImp) -> UserEntity:
    payload = decode_token(token, expected_type="access")
    try:
        user_id = UUID(str(payload["sub"]))
    except ValueError as e:
        raise InvalidTokenError("Invalid subject in token") from e
    user = await user_repo.find_by_id(user_id)
    if not user:
        raise UserNotFoundError()
    if not user.is_active:
        raise InactiveUserError()
    return user


async def get_current_user(
    token: Annotated[str | None, Depends(oauth2_scheme)], user_repo: UserRepo
) -> UserEntity:
    if not token:
        raise InvalidTokenError("Missing authentication: send an Authorization: Bearer token")
    return await _user_from_token(token, user_repo)


async def get_optional_user(
    token: Annotated[str | None, Depends(oauth2_scheme)], user_repo: UserRepo
) -> UserEntity | None:
    return await _user_from_token(token, user_repo) if token else None


CurrentUser = Annotated[UserEntity, Depends(get_current_user)]
OptionalUser = Annotated[UserEntity | None, Depends(get_optional_user)]


async def require_admin(user: CurrentUser) -> UserEntity:
    if user.role != UserRole.ADMIN:
        raise ForbiddenError("Admins only")
    return user


async def get_current_provider(user: CurrentUser, provider_repo: ProviderRepo) -> ProviderEntity:
    provider = await provider_repo.get_by_user_id(user.id)
    if not provider:
        raise NotFoundError("Create a provider profile first (POST /api/v1/providers)")
    if not provider.is_active:
        raise ForbiddenError("This provider profile is suspended")
    return provider


AdminUser = Annotated[UserEntity, Depends(require_admin)]
CurrentProvider = Annotated[ProviderEntity, Depends(get_current_provider)]
