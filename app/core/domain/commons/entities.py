from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(kw_only=True)
class UUIDEntity:
    id: UUID = field(default_factory=uuid4)


@dataclass(kw_only=True)
class TimeStampedEntity:
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)


@dataclass(kw_only=True)
class BaseEntity(TimeStampedEntity, UUIDEntity):
    pass
