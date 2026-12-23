import sqlalchemy as sa
from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import registry

from app.core.domain.provider.entities import ProviderEntity
from app.persistence.sqlalchemy.map_registry import MapperRegistry
from app.persistence.sqlalchemy.models._types import timestamps, uuid_pk

ProviderTable = Table(
    "providers",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("user_id", sa.Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
    Column("name", String(200), nullable=False),
    Column("about", Text, nullable=False, server_default=""),
    Column("address", String(500), nullable=False, server_default=""),
    Column("phone", String(20), nullable=True),
    Column("email", String(255), nullable=True),
    Column("logo_url", String(1024), nullable=True),
    Column("working_hours", String(200), nullable=False, server_default=""),
    Column("verified", Boolean, nullable=False, server_default=sa.false()),
    Column("is_active", Boolean, nullable=False, server_default=sa.true()),
    Column("rating", sa.Float, nullable=False, server_default="0"),
    Column("review_count", Integer, nullable=False, server_default="0"),
    Column("completed_jobs", Integer, nullable=False, server_default="0"),
    *timestamps(),
)


def map_provider_models(mapper_registry: registry) -> None:
    mapper_registry.map_imperatively(ProviderEntity, ProviderTable)
