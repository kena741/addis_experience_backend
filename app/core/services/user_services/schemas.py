from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, model_validator

from app.core.domain.user.entities import UserRole
from app.core.schemas.common import ORMModel


class RegisterSchema(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr | None = None
    phone: str | None = None
    password: str = Field(min_length=6, max_length=128)
    language_code: str = Field(default="en", max_length=8)

    @model_validator(mode="after")
    def _email_or_phone(self) -> "RegisterSchema":
        if not self.email and not self.phone:
            raise ValueError("Provide an email or a phone number")
        return self


class LoginSchema(BaseModel):
    identifier: str = Field(min_length=3, description="Email or phone number")
    password: str = Field(min_length=1)


class RefreshSchema(BaseModel):
    refresh_token: str


class UserOutputSchema(ORMModel):
    id: UUID
    first_name: str
    last_name: str
    full_name: str
    email: str | None
    phone: str | None
    role: UserRole
    is_active: bool
    language_code: str
    avatar_url: str | None
    created_at: datetime


class MeOutputSchema(UserOutputSchema):
    provider_id: UUID | None = None


class TokenSchema(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: MeOutputSchema


class UserUpdateSchema(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr | None = None
    phone: str | None = None
    language_code: str | None = Field(default=None, max_length=8)
    avatar_url: str | None = Field(default=None, max_length=1024)


class ChangePasswordSchema(BaseModel):
    current_password: str
    new_password: str = Field(min_length=6, max_length=128)


class AddressCreateSchema(BaseModel):
    label: str = Field(min_length=1, max_length=60)
    line: str = Field(min_length=1, max_length=500)
    is_default: bool = False
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class AddressUpdateSchema(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=60)
    line: str | None = Field(default=None, min_length=1, max_length=500)
    is_default: bool | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class AddressOutputSchema(ORMModel):
    id: UUID
    label: str
    line: str
    is_default: bool
    latitude: float | None
    longitude: float | None
    created_at: datetime


class AdminUserUpdateSchema(BaseModel):
    is_active: bool | None = None
    role: UserRole | None = None
