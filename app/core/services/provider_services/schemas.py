from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.core.schemas.common import ORMModel


class ProviderCreateSchema(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    about: str = Field(default="", max_length=5000)
    address: str = Field(default="", max_length=500)
    phone: str | None = None
    email: EmailStr | None = None
    logo_url: str | None = Field(default=None, max_length=1024)
    working_hours: str = Field(default="Mon – Sat · 8:00 AM – 6:00 PM", max_length=200)


class ProviderUpdateSchema(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    about: str | None = Field(default=None, max_length=5000)
    address: str | None = Field(default=None, max_length=500)
    phone: str | None = None
    email: EmailStr | None = None
    logo_url: str | None = Field(default=None, max_length=1024)
    working_hours: str | None = Field(default=None, max_length=200)


class ProviderAdminUpdateSchema(BaseModel):
    verified: bool | None = None
    is_active: bool | None = None


class ProviderSummarySchema(ORMModel):
    id: UUID
    name: str
    logo_url: str | None
    verified: bool
    rating: float
    review_count: int


class ProviderOutputSchema(ProviderSummarySchema):
    about: str
    address: str
    phone: str | None
    email: str | None
    working_hours: str
    is_active: bool
    completed_jobs: int
    created_at: datetime
