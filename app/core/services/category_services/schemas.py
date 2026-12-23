from uuid import UUID

from pydantic import BaseModel, Field

from app.core.schemas.common import ORMModel


class CategoryCreateSchema(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    icon: str | None = Field(default=None, max_length=100)
    color: str | None = Field(default=None, max_length=20)
    sub_categories: list[str] = Field(default_factory=list)
    sort_order: int = 0
    is_active: bool = True


class CategoryUpdateSchema(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    icon: str | None = Field(default=None, max_length=100)
    color: str | None = Field(default=None, max_length=20)
    sub_categories: list[str] | None = None
    sort_order: int | None = None
    is_active: bool | None = None


class CategoryOutputSchema(ORMModel):
    id: UUID
    name: str
    icon: str | None
    color: str | None
    sub_categories: list[str]
    sort_order: int
    is_active: bool
