from uuid import UUID

from app.core.domain.category.entities import CategoryEntity
from app.core.domain.category.protocols import CategoryRepositoryInterface
from app.core.domain.commons.exceptions import ConflictError, NotFoundError
from app.core.services.category_services.schemas import CategoryCreateSchema, CategoryUpdateSchema


def _clean(subs: list[str]) -> list[str]:
    seen: list[str] = []
    for s in subs:
        s = s.strip()
        if s and s not in seen:
            seen.append(s)
    return seen


async def create_category(repo: CategoryRepositoryInterface, data: CategoryCreateSchema) -> CategoryEntity:
    if await repo.get_by_name(data.name.strip()):
        raise ConflictError("A category with this name already exists")
    return await repo.create(
        CategoryEntity(**data.model_dump(exclude={"name", "sub_categories"}), name=data.name.strip(),
                       sub_categories=_clean(data.sub_categories))
    )


async def get_category(repo: CategoryRepositoryInterface, category_id: UUID) -> CategoryEntity:
    category = await repo.get_by_id(category_id)
    if not category:
        raise NotFoundError("Category not found")
    return category


async def update_category(
    repo: CategoryRepositoryInterface, category_id: UUID, data: CategoryUpdateSchema
) -> CategoryEntity:
    category = await get_category(repo, category_id)
    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    if "name" in changes:
        other = await repo.get_by_name(changes["name"].strip())
        if other and other.id != category.id:
            raise ConflictError("A category with this name already exists")
        changes["name"] = changes["name"].strip()
    if "sub_categories" in changes:
        changes["sub_categories"] = _clean(changes["sub_categories"])
    for key, value in changes.items():
        setattr(category, key, value)
    return await repo.update(category)


async def delete_category(repo: CategoryRepositoryInterface, category_id: UUID) -> None:
    """Categories with experiences are hidden, not deleted."""
    category = await get_category(repo, category_id)
    category.is_active = False
    await repo.update(category)
