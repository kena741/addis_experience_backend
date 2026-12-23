from uuid import UUID

from fastapi import APIRouter, status

from app.api.v1.dependency import AdminUser, CategoryRepo
from app.core.services.category_services import category_services as category_svc
from app.core.services.category_services.schemas import (
    CategoryCreateSchema,
    CategoryOutputSchema,
    CategoryUpdateSchema,
)

category_router = APIRouter(prefix="/categories", tags=["categories"])


@category_router.get("", response_model=list[CategoryOutputSchema])
async def list_categories(repo: CategoryRepo):
    return await repo.list(active_only=True)


@category_router.get("/all", response_model=list[CategoryOutputSchema])
async def list_all_categories(_: AdminUser, repo: CategoryRepo):
    return await repo.list(active_only=False)


@category_router.post("", response_model=CategoryOutputSchema, status_code=status.HTTP_201_CREATED)
async def create_category(data: CategoryCreateSchema, _: AdminUser, repo: CategoryRepo):
    return await category_svc.create_category(repo, data)


@category_router.patch("/{category_id}", response_model=CategoryOutputSchema)
async def update_category(category_id: UUID, data: CategoryUpdateSchema, _: AdminUser, repo: CategoryRepo):
    return await category_svc.update_category(repo, category_id, data)


@category_router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(category_id: UUID, _: AdminUser, repo: CategoryRepo) -> None:
    await category_svc.delete_category(repo, category_id)
