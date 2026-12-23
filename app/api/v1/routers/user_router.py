from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.v1.dependency import (
    AddressRepo,
    CategoryRepo,
    CurrentUser,
    ExperienceRepo,
    FavouriteRepo,
    ProviderRepo,
    UserRepo,
)
from app.core.domain.commons.exceptions import NotFoundError
from app.core.domain.user.entities import FavouriteEntity
from app.core.services.experience_services import experience_services as experience_svc
from app.core.services.experience_services.schemas import ExperienceOutputSchema
from app.core.services.user_services import user_services as user_svc
from app.core.services.user_services.schemas import (
    AddressCreateSchema,
    AddressOutputSchema,
    AddressUpdateSchema,
    ChangePasswordSchema,
    LoginSchema,
    MeOutputSchema,
    RefreshSchema,
    RegisterSchema,
    TokenSchema,
    UserUpdateSchema,
)

user_router = APIRouter(prefix="/users", tags=["users"])


@user_router.post("/register", response_model=TokenSchema, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterSchema, user_repo: UserRepo, provider_repo: ProviderRepo) -> TokenSchema:
    return await user_svc.register(user_repo, provider_repo, data)


@user_router.post("/login", response_model=TokenSchema)
async def login(data: LoginSchema, user_repo: UserRepo, provider_repo: ProviderRepo) -> TokenSchema:
    return await user_svc.login(user_repo, provider_repo, data.identifier, data.password)


@user_router.post("/login/form", response_model=TokenSchema, include_in_schema=False)
async def login_form(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], user_repo: UserRepo, provider_repo: ProviderRepo
) -> TokenSchema:
    """OAuth2 password form, used by the Swagger "Authorize" button."""
    return await user_svc.login(user_repo, provider_repo, form.username, form.password)


@user_router.post("/refresh", response_model=TokenSchema)
async def refresh(data: RefreshSchema, user_repo: UserRepo, provider_repo: ProviderRepo) -> TokenSchema:
    return await user_svc.refresh(user_repo, provider_repo, data.refresh_token)


@user_router.get("/me", response_model=MeOutputSchema)
async def get_me(user: CurrentUser, provider_repo: ProviderRepo) -> MeOutputSchema:
    return await user_svc.to_me(user, provider_repo)


@user_router.patch("/me", response_model=MeOutputSchema)
async def update_me(
    data: UserUpdateSchema, user: CurrentUser, user_repo: UserRepo, provider_repo: ProviderRepo
) -> MeOutputSchema:
    user = await user_svc.update_me(user_repo, user, data)
    return await user_svc.to_me(user, provider_repo)


@user_router.post("/me/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(data: ChangePasswordSchema, user: CurrentUser, user_repo: UserRepo) -> None:
    await user_svc.change_password(user_repo, user, data)


# ---- addresses ----
@user_router.get("/me/addresses", response_model=list[AddressOutputSchema])
async def list_addresses(user: CurrentUser, address_repo: AddressRepo):
    return await user_svc.list_addresses(address_repo, user)


@user_router.post("/me/addresses", response_model=AddressOutputSchema, status_code=status.HTTP_201_CREATED)
async def create_address(data: AddressCreateSchema, user: CurrentUser, address_repo: AddressRepo):
    return await user_svc.create_address(address_repo, user, data)


@user_router.patch("/me/addresses/{address_id}", response_model=AddressOutputSchema)
async def update_address(address_id: UUID, data: AddressUpdateSchema, user: CurrentUser, address_repo: AddressRepo):
    return await user_svc.update_address(address_repo, user, address_id, data)


@user_router.delete("/me/addresses/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_address(address_id: UUID, user: CurrentUser, address_repo: AddressRepo) -> None:
    await user_svc.delete_address(address_repo, user, address_id)


# ---- favourites ----
@user_router.get("/me/favourites", response_model=list[ExperienceOutputSchema])
async def list_favourites(
    user: CurrentUser,
    favourite_repo: FavouriteRepo,
    experience_repo: ExperienceRepo,
    provider_repo: ProviderRepo,
    category_repo: CategoryRepo,
):
    ids = await favourite_repo.list_experience_ids(user.id)
    found = {e.id: e for e in await experience_repo.get_by_ids(ids)}
    experiences = [found[i] for i in ids if i in found and found[i].is_active]
    return await experience_svc.to_outputs(experiences, provider_repo, category_repo, favourite_repo, user)


@user_router.put("/me/favourites/{experience_id}", status_code=status.HTTP_204_NO_CONTENT)
async def add_favourite(
    experience_id: UUID, user: CurrentUser, favourite_repo: FavouriteRepo, experience_repo: ExperienceRepo
) -> None:
    experience = await experience_repo.get_by_id(experience_id)
    if not experience or not experience.is_active:
        raise NotFoundError("Experience not found")
    if not await favourite_repo.get(user.id, experience_id):
        await favourite_repo.add(FavouriteEntity(user_id=user.id, experience_id=experience_id))


@user_router.delete("/me/favourites/{experience_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_favourite(experience_id: UUID, user: CurrentUser, favourite_repo: FavouriteRepo) -> None:
    favourite = await favourite_repo.get(user.id, experience_id)
    if favourite:
        await favourite_repo.delete(favourite)
