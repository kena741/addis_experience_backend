from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.core.domain.commons.entities import BaseEntity


@dataclass(kw_only=True)
class ChatThreadEntity(BaseEntity):
    customer_id: UUID
    provider_id: UUID
    provider_user_id: UUID
    experience_id: UUID | None = None
    pinned_message_id: UUID | None = None
    last_message_at: datetime | None = None


@dataclass(kw_only=True)
class ChatParticipantEntity(BaseEntity):
    """Per-user view state of a thread."""

    thread_id: UUID
    user_id: UUID
    muted: bool = False
    archived: bool = False
    last_read_at: datetime | None = None
    cleared_at: datetime | None = None


@dataclass(kw_only=True)
class ChatMessageEntity(BaseEntity):
    thread_id: UUID
    sender_id: UUID
    text: str = ""
    voice_url: str | None = None
    voice_seconds: int | None = None
    reply_to_id: UUID | None = None
    edited: bool = False


@dataclass(kw_only=True)
class ChatReactionEntity(BaseEntity):
    message_id: UUID
    user_id: UUID
    emoji: str
