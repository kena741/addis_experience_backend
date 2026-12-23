import sqlalchemy as sa
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Table
from sqlalchemy.orm import registry

from app.core.domain.coupon.entities import CouponEntity
from app.persistence.sqlalchemy.map_registry import MapperRegistry
from app.persistence.sqlalchemy.models._types import money, timestamps, uuid_pk

CouponTable = Table(
    "coupons",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("code", String(40), nullable=False, unique=True),
    Column("title", String(200), nullable=False),
    Column("percent", sa.Numeric(5, 2), nullable=False),
    Column("max_discount", money(), nullable=True),
    Column("min_order", money(), nullable=True),
    Column("category_id", sa.Uuid, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True),
    Column("expires_at", DateTime(timezone=True), nullable=True),
    Column("max_uses", Integer, nullable=True),
    Column("per_user_limit", Integer, nullable=False, server_default="1"),
    Column("used_count", Integer, nullable=False, server_default="0"),
    Column("is_active", Boolean, nullable=False, server_default=sa.true()),
    *timestamps(),
)


def map_coupon_models(mapper_registry: registry) -> None:
    mapper_registry.map_imperatively(CouponEntity, CouponTable)
