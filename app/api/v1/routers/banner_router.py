from uuid import UUID

from fastapi import APIRouter, status

from app.api.v1.dependency import AdminUser, BannerRepo
from app.core.services.banner_services import banner_services as banner_svc
from app.core.services.banner_services.schemas import BannerCreateSchema, BannerOutputSchema, BannerUpdateSchema

banner_router = APIRouter(prefix="/banners", tags=["banners"])


@banner_router.get("", response_model=list[BannerOutputSchema])
async def list_banners(repo: BannerRepo):
    return await banner_svc.get_banners(repo, active_only=True)


@banner_router.post("/{banner_id}/click", status_code=status.HTTP_204_NO_CONTENT)
async def record_click(banner_id: UUID, repo: BannerRepo) -> None:
    await banner_svc.record_click(repo, banner_id)


@banner_router.get("/all", response_model=list[BannerOutputSchema])
async def list_all_banners(_: AdminUser, repo: BannerRepo):
    return await banner_svc.get_banners(repo, active_only=False)


@banner_router.post("", response_model=BannerOutputSchema, status_code=status.HTTP_201_CREATED)
async def create_banner(data: BannerCreateSchema, _: AdminUser, repo: BannerRepo):
    return await banner_svc.create_banner(repo, data)


@banner_router.patch("/{banner_id}", response_model=BannerOutputSchema)
async def update_banner(banner_id: UUID, data: BannerUpdateSchema, _: AdminUser, repo: BannerRepo):
    return await banner_svc.update_banner(repo, banner_id, data)


@banner_router.delete("/{banner_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_banner(banner_id: UUID, _: AdminUser, repo: BannerRepo) -> None:
    await banner_svc.delete_banner(repo, banner_id)
