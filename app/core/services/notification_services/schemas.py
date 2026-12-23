from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.core.schemas.common import ORMModel


class NotificationOutputSchema(ORMModel):
    id: UUID
    title: str
    body: str
    kind: str
    data: dict
    read: bool
    created_at: datetime


class NotificationPageSchema(BaseModel):
    items: list[NotificationOutputSchema]
    total: int
    unread: int
    limit: int
    offset: int
