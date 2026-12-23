import sqlalchemy as sa
from sqlalchemy import Boolean, Column, ForeignKey, String, Table, UniqueConstraint
from sqlalchemy.orm import registry

from app.core.domain.user.entities import AddressEntity, FavouriteEntity, UserEntity, UserRole
from app.persistence.sqlalchemy.map_registry import MapperRegistry
from app.persistence.sqlalchemy.models._types import enum_column, timestamps, uuid_pk

UserTable = Table(
    "users",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("first_name", String(100), nullable=False),
    Column("last_name", String(100), nullable=False),
    Column("email", String(255), nullable=True, unique=True),
    Column("phone", String(20), nullable=True, unique=True),
    Column("password_hash", String(255), nullable=False),
    Column("role", enum_column(UserRole, "user_role"), nullable=False, server_default=UserRole.CUSTOMER.value),
    Column("is_active", Boolean, nullable=False, server_default=sa.true()),
    Column("language_code", String(8), nullable=False, server_default="en"),
    Column("avatar_url", String(1024), nullable=True),
    *timestamps(),
)

AddressTable = Table(
    "addresses",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("user_id", sa.Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("label", String(60), nullable=False),
    Column("line", String(500), nullable=False),
    Column("is_default", Boolean, nullable=False, server_default=sa.false()),
    Column("latitude", sa.Float, nullable=True),
    Column("longitude", sa.Float, nullable=True),
    *timestamps(),
)

FavouriteTable = Table(
    "favourites",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("user_id", sa.Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("experience_id", sa.Uuid, ForeignKey("experiences.id", ondelete="CASCADE"), nullable=False),
    *timestamps(),
    UniqueConstraint("user_id", "experience_id", name="uq_favourite_user_experience"),
)


def map_user_models(mapper_registry: registry) -> None:
    mapper_registry.map_imperatively(UserEntity, UserTable)
    mapper_registry.map_imperatively(AddressEntity, AddressTable)
    mapper_registry.map_imperatively(FavouriteEntity, FavouriteTable)
