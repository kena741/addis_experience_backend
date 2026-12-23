import sqlalchemy as sa
from sqlalchemy import CheckConstraint, Column, ForeignKey, Integer, Table, Text
from sqlalchemy.orm import registry

from app.core.domain.review.entities import ReviewEntity
from app.persistence.sqlalchemy.map_registry import MapperRegistry
from app.persistence.sqlalchemy.models._types import timestamps, uuid_pk

ReviewTable = Table(
    "reviews",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("booking_id", sa.Uuid, ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, unique=True),
    Column("customer_id", sa.Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("provider_id", sa.Uuid, ForeignKey("providers.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("experience_id", sa.Uuid, ForeignKey("experiences.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("rating", Integer, nullable=False),
    Column("comment", Text, nullable=False, server_default=""),
    *timestamps(),
    CheckConstraint("rating BETWEEN 1 AND 5", name="ck_review_rating_range"),
)


def map_review_models(mapper_registry: registry) -> None:
    mapper_registry.map_imperatively(ReviewEntity, ReviewTable)
