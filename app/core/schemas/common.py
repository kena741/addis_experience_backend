from decimal import Decimal
from typing import Annotated, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, PlainSerializer

# Money is stored as Decimal and sent to clients as a JSON number.
Money = Annotated[Decimal, PlainSerializer(lambda v: float(v), return_type=float, when_used="json")]

T = TypeVar("T")


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PageSchema(BaseModel, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int


class MessageSchema(BaseModel):
    message: str
