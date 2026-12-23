from uuid import UUID

from app.core.domain.commons.entities import utcnow
from app.core.domain.commons.exceptions import ConflictError, NotFoundError
from app.core.domain.provider.entities import ProviderEntity
from app.core.domain.provider.protocols import ProviderRepositoryInterface
from app.core.domain.user.entities import UserEntity, UserRole
from app.core.domain.user.protocols import UserRepositoryInterface
from app.core.services.provider_services.schemas import (
    ProviderAdminUpdateSchema,
    ProviderCreateSchema,
    ProviderUpdateSchema,
)
from app.core.services.user_services.phone import normalize_phone


async def become_provider(
    provider_repo: ProviderRepositoryInterface,
    user_repo: UserRepositoryInterface,
    user: UserEntity,
    data: ProviderCreateSchema,
) -> ProviderEntity:
    if await provider_repo.get_by_user_id(user.id):
        raise ConflictError("You already have a provider profile")
    provider = await provider_repo.create(
        ProviderEntity(
            user_id=user.id,
            name=data.name.strip(),
            about=data.about,
            address=data.address,
            phone=normalize_phone(data.phone) if data.phone else user.phone,
            email=(data.email or user.email),
            logo_url=data.logo_url,
            working_hours=data.working_hours,
        )
    )
    if user.role == UserRole.CUSTOMER:
        user.role = UserRole.PROVIDER
        await user_repo.update(user)
    return provider


async def get_provider(provider_repo: ProviderRepositoryInterface, provider_id: UUID) -> ProviderEntity:
    provider = await provider_repo.get_by_id(provider_id)
    if not provider or not provider.is_active:
        raise NotFoundError("Provider not found")
    return provider


async def update_provider(
    provider_repo: ProviderRepositoryInterface, provider: ProviderEntity, data: ProviderUpdateSchema
) -> ProviderEntity:
    changes = data.model_dump(exclude_unset=True)
    if changes.get("phone"):
        changes["phone"] = normalize_phone(changes["phone"])
    for key, value in changes.items():
        if value is None and key in {"name", "about", "address", "working_hours"}:
            continue
        setattr(provider, key, value)
    return await provider_repo.update(provider)


async def admin_update_provider(
    provider_repo: ProviderRepositoryInterface, provider_id: UUID, data: ProviderAdminUpdateSchema
) -> ProviderEntity:
    provider = await provider_repo.get_by_id(provider_id)
    if not provider:
        raise NotFoundError("Provider not found")
    for key, value in data.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(provider, key, value)
    provider.updated_at = utcnow()
    return await provider_repo.update(provider)
