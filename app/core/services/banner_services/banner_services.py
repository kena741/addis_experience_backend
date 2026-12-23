from uuid import UUID

from app.core.domain.banner.entities import BannerEntity
from app.core.domain.banner.protocols import BannerRepositoryInterface
from app.core.domain.commons.exceptions import NotFoundError
from app.core.services.banner_services.schemas import BannerCreateSchema, BannerUpdateSchema


async def create_banner(repo: BannerRepositoryInterface, data: BannerCreateSchema) -> BannerEntity:
    return await repo.create(BannerEntity(**data.model_dump()))


async def get_banners(repo: BannerRepositoryInterface, *, active_only: bool) -> list[BannerEntity]:
    return await repo.get_all(active_only=active_only)


async def _get(repo: BannerRepositoryInterface, banner_id: UUID) -> BannerEntity:
    banner = await repo.get_by_id(banner_id)
    if not banner:
        raise NotFoundError("Banner not found")
    return banner


async def update_banner(repo: BannerRepositoryInterface, banner_id: UUID, data: BannerUpdateSchema) -> BannerEntity:
    banner = await _get(repo, banner_id)
    for key, value in data.model_dump(exclude_unset=True).items():
        if value is None and key in {"image_url", "sort_order", "is_active"}:
            continue
        setattr(banner, key, value)
    return await repo.update(banner)


async def delete_banner(repo: BannerRepositoryInterface, banner_id: UUID) -> None:
    await repo.delete(await _get(repo, banner_id))


async def record_click(repo: BannerRepositoryInterface, banner_id: UUID) -> None:
    await _get(repo, banner_id)
    await repo.increment_click_count(banner_id)
