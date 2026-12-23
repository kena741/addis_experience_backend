from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class ThreadStartSchema(BaseModel):
    provider_id: UUID | None = None
    experience_id: UUID | None = None
    booking_id: UUID | None = None

    @model_validator(mode="after")
    def _target(self) -> "ThreadStartSchema":
        if not (self.provider_id or self.experience_id or self.booking_id):
            raise ValueError("Give a provider_id, experience_id or booking_id")
        return self


class ThreadStateSchema(BaseModel):
    muted: bool | None = None
    archived: bool | None = None


class MessageCreateSchema(BaseModel):
    text: str = Field(default="", max_length=4000)
    voice_url: str | None = Field(default=None, max_length=1024)
    voice_seconds: int | None = Field(default=None, ge=1, le=600)
    reply_to_id: UUID | None = None

    @model_validator(mode="after")
    def _content(self) -> "MessageCreateSchema":
        if not self.text.strip() and not self.voice_url:
            raise ValueError("A message needs text or a voice note")
        if self.voice_url and not self.voice_seconds:
            raise ValueError("voice_seconds is required with voice_url")
        return self


class MessageEditSchema(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class ReactionSchema(BaseModel):
    emoji: str = Field(min_length=1, max_length=16)


class ReplyPreviewSchema(BaseModel):
    id: UUID
    preview: str
    mine: bool


class MessageOutputSchema(BaseModel):
    id: UUID
    thread_id: UUID
    sender_id: UUID
    mine: bool
    text: str
    voice_url: str | None
    voice_seconds: int | None
    is_voice: bool
    preview: str
    reply_to: ReplyPreviewSchema | None = None
    edited: bool
    reactions: dict[str, int] = Field(default_factory=dict)
    my_reaction: str | None = None
    created_at: datetime


class ThreadOutputSchema(BaseModel):
    id: UUID
    name: str
    avatar_url: str | None
    verified: bool
    provider_id: UUID
    customer_id: UUID
    experience_id: UUID | None
    service_name: str | None
    last_message: MessageOutputSchema | None
    pinned_message: MessageOutputSchema | None
    unread: int
    muted: bool
    archived: bool
    last_message_at: datetime | None
