import sqlalchemy as sa
from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import registry

from app.core.domain.experience.entities import ExperienceEntity
from app.persistence.sqlalchemy.map_registry import MapperRegistry
from app.persistence.sqlalchemy.models._types import money, timestamps, uuid_pk

ExperienceTable = Table(
    "experiences",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("provider_id", sa.Uuid, ForeignKey("providers.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("category_id", sa.Uuid, ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False, index=True),
    Column("sub_category", String(100), nullable=True),
    Column("name", String(200), nullable=False),
    Column("description", Text, nullable=False, server_default=""),
    Column("price", money(), nullable=False),
    Column("discount_percent", sa.Numeric(5, 2), nullable=False, server_default="0"),
    Column("prepay_percent", Integer, nullable=False, server_default="0"),
    Column("images", sa.JSON, nullable=False, default=list),
    Column("time_slots", sa.JSON, nullable=False, default=list),
    Column("duration_minutes", Integer, nullable=True),
    Column("max_quantity", Integer, nullable=False, server_default="20"),
    Column("location", String(500), nullable=True),
    Column("featured", Boolean, nullable=False, server_default=sa.false()),
    Column("recurring", Boolean, nullable=False, server_default=sa.false()),
    Column("is_active", Boolean, nullable=False, server_default=sa.true()),
    Column("rating", sa.Float, nullable=False, server_default="0"),
    Column("review_count", Integer, nullable=False, server_default="0"),
    *timestamps(),
)


def map_experience_models(mapper_registry: registry) -> None:
    mapper_registry.map_imperatively(ExperienceEntity, ExperienceTable)
