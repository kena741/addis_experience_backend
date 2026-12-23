import sqlalchemy as sa
from sqlalchemy import Boolean, Column, ForeignKey, String, Table, Text
from sqlalchemy.orm import registry

from app.core.domain.notification.entities import NotificationEntity
from app.persistence.sqlalchemy.map_registry import MapperRegistry
from app.persistence.sqlalchemy.models._types import timestamps, uuid_pk

NotificationTable = Table(
    "notifications",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("user_id", sa.Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("title", String(200), nullable=False),
    Column("body", Text, nullable=False),
    Column("kind", String(40), nullable=False, server_default="general"),
    Column("data", sa.JSON, nullable=False, default=dict),
    Column("read", Boolean, nullable=False, server_default=sa.false()),
    *timestamps(),
)


def map_notification_models(mapper_registry: registry) -> None:
    mapper_registry.map_imperatively(NotificationEntity, NotificationTable)
