from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.schemas.common import ORMModel


class ReviewCreateSchema(BaseModel):
    booking_id: UUID
    rating: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=2000)


class ReviewOutputSchema(ORMModel):
    id: UUID
    booking_id: UUID
    experience_id: UUID
    provider_id: UUID
    rating: int
    comment: str
    customer_name: str | None = None
    customer_avatar_url: str | None = None
    created_at: datetime
