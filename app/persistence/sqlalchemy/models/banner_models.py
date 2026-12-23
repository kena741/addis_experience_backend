import sqlalchemy as sa
from sqlalchemy import Boolean, Column, Integer, String, Table
from sqlalchemy.orm import registry

from app.core.domain.banner.entities import BannerEntity
from app.persistence.sqlalchemy.map_registry import MapperRegistry
from app.persistence.sqlalchemy.models._types import timestamps, uuid_pk

BannerTable = Table(
    "banners",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("image_url", String(1024), nullable=False),
    Column("title", String(200), nullable=True),
    Column("redirect_url", String(2048), nullable=True),
    Column("sort_order", Integer, nullable=False, server_default="0"),
    Column("is_active", Boolean, nullable=False, server_default=sa.true()),
    Column("click_count", Integer, nullable=False, server_default="0"),
    *timestamps(),
)


def map_banner_models(mapper_registry: registry) -> None:
    mapper_registry.map_imperatively(BannerEntity, BannerTable)
