from enum import StrEnum

import sqlalchemy as sa
from sqlalchemy import Column, DateTime, func


def enum_column(enum_cls: type[StrEnum], name: str, **kwargs) -> sa.Enum:
    return sa.Enum(
        enum_cls,
        name=name,
        native_enum=False,
        length=32,
        values_callable=lambda e: [m.value for m in e],
        validate_strings=True,
        **kwargs,
    )


def money() -> sa.Numeric:
    return sa.Numeric(12, 2)


def timestamps() -> list[Column]:
    return [
        Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
        Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    ]


def uuid_pk() -> Column:
    return Column("id", sa.Uuid, primary_key=True)
