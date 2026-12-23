import sqlalchemy as sa
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Table, Text, UniqueConstraint
from sqlalchemy.orm import registry

from app.core.domain.chat.entities import (
    ChatMessageEntity,
    ChatParticipantEntity,
    ChatReactionEntity,
    ChatThreadEntity,
)
from app.persistence.sqlalchemy.map_registry import MapperRegistry
from app.persistence.sqlalchemy.models._types import timestamps, uuid_pk

ChatThreadTable = Table(
    "chat_threads",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("customer_id", sa.Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("provider_id", sa.Uuid, ForeignKey("providers.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("provider_user_id", sa.Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("experience_id", sa.Uuid, ForeignKey("experiences.id", ondelete="SET NULL"), nullable=True),
    Column("pinned_message_id", sa.Uuid, nullable=True),
    Column("last_message_at", DateTime(timezone=True), nullable=True),
    *timestamps(),
)

ChatParticipantTable = Table(
    "chat_participants",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("thread_id", sa.Uuid, ForeignKey("chat_threads.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", sa.Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("muted", Boolean, nullable=False, server_default=sa.false()),
    Column("archived", Boolean, nullable=False, server_default=sa.false()),
    Column("last_read_at", DateTime(timezone=True), nullable=True),
    Column("cleared_at", DateTime(timezone=True), nullable=True),
    *timestamps(),
    UniqueConstraint("thread_id", "user_id", name="uq_chat_participant"),
)

ChatMessageTable = Table(
    "chat_messages",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("thread_id", sa.Uuid, ForeignKey("chat_threads.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("sender_id", sa.Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("text", Text, nullable=False, server_default=""),
    Column("voice_url", String(1024), nullable=True),
    Column("voice_seconds", Integer, nullable=True),
    Column("reply_to_id", sa.Uuid, ForeignKey("chat_messages.id", ondelete="SET NULL"), nullable=True),
    Column("edited", Boolean, nullable=False, server_default=sa.false()),
    *timestamps(),
)

ChatReactionTable = Table(
    "chat_reactions",
    MapperRegistry.metadata,
    uuid_pk(),
    Column("message_id", sa.Uuid, ForeignKey("chat_messages.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("user_id", sa.Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("emoji", String(16), nullable=False),
    *timestamps(),
    UniqueConstraint("message_id", "user_id", name="uq_chat_reaction_user"),
)


def map_chat_models(mapper_registry: registry) -> None:
    mapper_registry.map_imperatively(ChatThreadEntity, ChatThreadTable)
    mapper_registry.map_imperatively(ChatParticipantEntity, ChatParticipantTable)
    mapper_registry.map_imperatively(ChatMessageEntity, ChatMessageTable)
    mapper_registry.map_imperatively(ChatReactionEntity, ChatReactionTable)
