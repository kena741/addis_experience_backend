from uuid import UUID

from app.core.domain.commons.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.core.domain.provider.protocols import ProviderRepositoryInterface
from app.core.domain.user.entities import AddressEntity, UserEntity
from app.core.domain.user.exceptions import InactiveUserError, UserAlreadyExistsError, UserNotFoundError
from app.core.domain.user.protocols import AddressRepositoryInterface, UserRepositoryInterface
from app.core.security.auth_exceptions import InvalidCredentialsError
from app.core.security.jwt import decode_token, issue_access_and_refresh_tokens
from app.core.security.password import hash_password, verify_password
from app.core.services.user_services.phone import normalize_phone
from app.core.services.user_services.schemas import (
    AddressCreateSchema,
    AddressUpdateSchema,
    ChangePasswordSchema,
    MeOutputSchema,
    RegisterSchema,
    TokenSchema,
    UserUpdateSchema,
)


async def to_me(user: UserEntity, provider_repo: ProviderRepositoryInterface) -> MeOutputSchema:
    provider = await provider_repo.get_by_user_id(user.id)
    out = MeOutputSchema.model_validate(user)
    out.provider_id = provider.id if provider else None
    return out


async def _tokens_for(user: UserEntity, provider_repo: ProviderRepositoryInterface) -> TokenSchema:
    access, refresh = issue_access_and_refresh_tokens(str(user.id))
    return TokenSchema(access_token=access, refresh_token=refresh, user=await to_me(user, provider_repo))


async def _ensure_unique(
    user_repo: UserRepositoryInterface, *, email: str | None, phone: str | None, exclude: UUID | None = None
) -> None:
    if email:
        existing = await user_repo.find_by_email(email)
        if existing and existing.id != exclude:
            raise UserAlreadyExistsError("An account with this email already exists")
    if phone:
        existing = await user_repo.find_by_phone(phone)
        if existing and existing.id != exclude:
            raise UserAlreadyExistsError("An account with this phone number already exists")


async def register(
    user_repo: UserRepositoryInterface, provider_repo: ProviderRepositoryInterface, data: RegisterSchema
) -> TokenSchema:
    email = data.email.lower() if data.email else None
    phone = normalize_phone(data.phone) if data.phone else None
    await _ensure_unique(user_repo, email=email, phone=phone)
    user = await user_repo.create(
        UserEntity(
            first_name=data.first_name.strip(),
            last_name=data.last_name.strip(),
            email=email,
            phone=phone,
            password_hash=hash_password(data.password),
            language_code=data.language_code,
        )
    )
    return await _tokens_for(user, provider_repo)


async def _find_by_identifier(user_repo: UserRepositoryInterface, identifier: str) -> UserEntity | None:
    identifier = identifier.strip()
    if "@" in identifier:
        return await user_repo.find_by_email(identifier.lower())
    try:
        return await user_repo.find_by_phone(normalize_phone(identifier))
    except Exception:
        return None


async def login(
    user_repo: UserRepositoryInterface, provider_repo: ProviderRepositoryInterface, identifier: str, password: str
) -> TokenSchema:
    user = await _find_by_identifier(user_repo, identifier)
    if not user or not verify_password(password, user.password_hash):
        raise InvalidCredentialsError()
    if not user.is_active:
        raise InactiveUserError()
    return await _tokens_for(user, provider_repo)


async def refresh(
    user_repo: UserRepositoryInterface, provider_repo: ProviderRepositoryInterface, refresh_token: str
) -> TokenSchema:
    payload = decode_token(refresh_token, expected_type="refresh")
    user = await user_repo.find_by_id(UUID(str(payload["sub"])))
    if not user:
        raise UserNotFoundError()
    if not user.is_active:
        raise InactiveUserError()
    return await _tokens_for(user, provider_repo)


async def update_me(user_repo: UserRepositoryInterface, user: UserEntity, data: UserUpdateSchema) -> UserEntity:
    changes = data.model_dump(exclude_unset=True)
    if "email" in changes and changes["email"]:
        changes["email"] = changes["email"].lower()
    if "phone" in changes and changes["phone"]:
        changes["phone"] = normalize_phone(changes["phone"])
    if not changes.get("email", user.email) and not changes.get("phone", user.phone):
        raise ValidationError("Keep an email or a phone number on the account")
    await _ensure_unique(user_repo, email=changes.get("email"), phone=changes.get("phone"), exclude=user.id)
    for key, value in changes.items():
        if key in {"first_name", "last_name"} and value is None:
            continue
        setattr(user, key, value)
    return await user_repo.update(user)


async def change_password(user_repo: UserRepositoryInterface, user: UserEntity, data: ChangePasswordSchema) -> None:
    if not verify_password(data.current_password, user.password_hash):
        raise InvalidCredentialsError("Current password is incorrect")
    user.password_hash = hash_password(data.new_password)
    await user_repo.update(user)


# ---- addresses ----
async def list_addresses(address_repo: AddressRepositoryInterface, user: UserEntity) -> list[AddressEntity]:
    return await address_repo.list_for_user(user.id)


async def create_address(
    address_repo: AddressRepositoryInterface, user: UserEntity, data: AddressCreateSchema
) -> AddressEntity:
    existing = await address_repo.list_for_user(user.id)
    make_default = data.is_default or not existing
    if make_default:
        await address_repo.clear_default(user.id)
    return await address_repo.create(
        AddressEntity(user_id=user.id, **data.model_dump(exclude={"is_default"}), is_default=make_default)
    )


async def _own_address(address_repo: AddressRepositoryInterface, user: UserEntity, address_id: UUID) -> AddressEntity:
    address = await address_repo.get_by_id(address_id)
    if not address:
        raise NotFoundError("Address not found")
    if address.user_id != user.id:
        raise ForbiddenError()
    return address


async def update_address(
    address_repo: AddressRepositoryInterface, user: UserEntity, address_id: UUID, data: AddressUpdateSchema
) -> AddressEntity:
    address = await _own_address(address_repo, user, address_id)
    changes = data.model_dump(exclude_unset=True)
    if changes.pop("is_default", None):
        await address_repo.clear_default(user.id)
        address.is_default = True
    for key, value in changes.items():
        if value is not None or key in {"latitude", "longitude"}:
            setattr(address, key, value)
    return await address_repo.update(address)


async def delete_address(address_repo: AddressRepositoryInterface, user: UserEntity, address_id: UUID) -> None:
    address = await _own_address(address_repo, user, address_id)
    was_default = address.is_default
    await address_repo.delete(address)
    if was_default:
        remaining = await address_repo.list_for_user(user.id)
        if remaining:
            remaining[0].is_default = True
            await address_repo.update(remaining[0])
