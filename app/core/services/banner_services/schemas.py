from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.schemas.common import ORMModel


class BannerCreateSchema(BaseModel):
    image_url: str = Field(min_length=1, max_length=1024)
    title: str | None = Field(default=None, max_length=200)
    redirect_url: str | None = Field(default=None, max_length=2048)
    sort_order: int = 0
    is_active: bool = True


class BannerUpdateSchema(BaseModel):
    image_url: str | None = Field(default=None, min_length=1, max_length=1024)
    title: str | None = Field(default=None, max_length=200)
    redirect_url: str | None = Field(default=None, max_length=2048)
    sort_order: int | None = None
    is_active: bool | None = None


class BannerOutputSchema(ORMModel):
    id: UUID
    image_url: str
    title: str | None
    redirect_url: str | None
    sort_order: int
    is_active: bool
    click_count: int
    created_at: datetime
