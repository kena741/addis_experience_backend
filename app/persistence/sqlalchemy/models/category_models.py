import sqlalchemy as sa
from sqlalchemy import Boolean, Column, Integer, String, Table
from sqlalchemy.orm import registry

from app.core.domain.category.entities import CategoryEntity
from app.persistence.sqlalchemy.map_registry import MapperRegistry
from app.persistence.sqlalchemy.models._types import timestamps, uuid_pk

CategoryTable = Table(
    "categories",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("name", String(100), nullable=False, unique=True),
    Column("icon", String(100), nullable=True),
    Column("color", String(20), nullable=True),
    Column("sub_categories", sa.JSON, nullable=False, default=list),
    Column("sort_order", Integer, nullable=False, server_default="0"),
    Column("is_active", Boolean, nullable=False, server_default=sa.true()),
    *timestamps(),
)


def map_category_models(mapper_registry: registry) -> None:
    mapper_registry.map_imperatively(CategoryEntity, CategoryTable)
