from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from app.core.domain.commons.entities import BaseEntity


class UserRole(StrEnum):
    CUSTOMER = "customer"
    PROVIDER = "provider"
    ADMIN = "admin"


@dataclass(kw_only=True)
class UserEntity(BaseEntity):
    first_name: str
    last_name: str
    email: str | None = None
    phone: str | None = None
    password_hash: str
    role: UserRole = UserRole.CUSTOMER
    is_active: bool = True
    language_code: str = "en"
    avatar_url: str | None = None

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN


@dataclass(kw_only=True)
class AddressEntity(BaseEntity):
    user_id: UUID
    label: str
    line: str
    is_default: bool = False
    latitude: float | None = None
    longitude: float | None = None


@dataclass(kw_only=True)
class FavouriteEntity(BaseEntity):
    user_id: UUID
    experience_id: UUID
