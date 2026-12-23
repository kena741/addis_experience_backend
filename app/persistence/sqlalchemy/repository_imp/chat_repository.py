from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select

from app.core.domain.chat.entities import (
    ChatMessageEntity,
    ChatParticipantEntity,
    ChatReactionEntity,
    ChatThreadEntity,
)
from app.core.domain.chat.protocols import ChatRepositoryInterface
from app.persistence.sqlalchemy.repository_imp._base import SessionRepository


class ChatRepositoryImp(SessionRepository, ChatRepositoryInterface):
    # ---- threads ----
    async def create_thread(self, thread: ChatThreadEntity) -> ChatThreadEntity:
        return await self._add(thread)

    async def get_thread(self, thread_id: UUID) -> ChatThreadEntity | None:
        return await self.db_session.get(ChatThreadEntity, thread_id)

    async def find_thread(
        self, customer_id: UUID, provider_id: UUID, experience_id: UUID | None
    ) -> ChatThreadEntity | None:
        stmt = select(ChatThreadEntity).where(
            ChatThreadEntity.customer_id == customer_id, ChatThreadEntity.provider_id == provider_id
        )
        stmt = stmt.where(
            ChatThreadEntity.experience_id.is_(None)
            if experience_id is None
            else ChatThreadEntity.experience_id == experience_id
        )
        return (await self.db_session.execute(stmt.limit(1))).scalar_one_or_none()

    async def update_thread(self, thread: ChatThreadEntity) -> ChatThreadEntity:
        return await self._save(thread)

    async def list_threads_for_user(self, user_id: UUID) -> list[tuple[ChatThreadEntity, ChatParticipantEntity]]:
        result = await self.db_session.execute(
            select(ChatThreadEntity, ChatParticipantEntity)
            .join(ChatParticipantEntity, ChatParticipantEntity.thread_id == ChatThreadEntity.id)
            .where(ChatParticipantEntity.user_id == user_id)
            .order_by(func.coalesce(ChatThreadEntity.last_message_at, ChatThreadEntity.created_at).desc())
        )
        return [(t, p) for t, p in result.all()]

    # ---- participants ----
    async def add_participant(self, participant: ChatParticipantEntity) -> ChatParticipantEntity:
        return await self._add(participant)

    async def get_participant(self, thread_id: UUID, user_id: UUID) -> ChatParticipantEntity | None:
        result = await self.db_session.execute(
            select(ChatParticipantEntity).where(
                ChatParticipantEntity.thread_id == thread_id, ChatParticipantEntity.user_id == user_id
            )
        )
        return result.scalar_one_or_none()

    async def get_participants(self, thread_id: UUID) -> list[ChatParticipantEntity]:
        result = await self.db_session.execute(
            select(ChatParticipantEntity).where(ChatParticipantEntity.thread_id == thread_id)
        )
        return list(result.scalars().all())

    async def update_participant(self, participant: ChatParticipantEntity) -> ChatParticipantEntity:
        return await self._save(participant)

    # ---- messages ----
    async def add_message(self, message: ChatMessageEntity) -> ChatMessageEntity:
        return await self._add(message)

    async def get_message(self, message_id: UUID) -> ChatMessageEntity | None:
        return await self.db_session.get(ChatMessageEntity, message_id)

    async def update_message(self, message: ChatMessageEntity) -> ChatMessageEntity:
        return await self._save(message)

    async def delete_message(self, message: ChatMessageEntity) -> None:
        await self._remove(message)

    async def list_messages(
        self, thread_id: UUID, *, after: datetime | None, before: datetime | None, limit: int
    ) -> list[ChatMessageEntity]:
        stmt = select(ChatMessageEntity).where(ChatMessageEntity.thread_id == thread_id)
        if after:
            stmt = stmt.where(ChatMessageEntity.created_at > after)
        if before:
            stmt = stmt.where(ChatMessageEntity.created_at < before)
        result = await self.db_session.execute(stmt.order_by(ChatMessageEntity.created_at.desc()).limit(limit))
        return list(reversed(result.scalars().all()))

    async def last_message(self, thread_id: UUID, *, after: datetime | None) -> ChatMessageEntity | None:
        stmt = select(ChatMessageEntity).where(ChatMessageEntity.thread_id == thread_id)
        if after:
            stmt = stmt.where(ChatMessageEntity.created_at > after)
        result = await self.db_session.execute(stmt.order_by(ChatMessageEntity.created_at.desc()).limit(1))
        return result.scalar_one_or_none()

    async def count_unread(self, thread_id: UUID, user_id: UUID, *, after: datetime | None) -> int:
        stmt = select(func.count()).where(
            ChatMessageEntity.thread_id == thread_id, ChatMessageEntity.sender_id != user_id
        )
        if after:
            stmt = stmt.where(ChatMessageEntity.created_at > after)
        return int(await self.db_session.scalar(stmt) or 0)

    # ---- reactions ----
    async def get_reaction(self, message_id: UUID, user_id: UUID) -> ChatReactionEntity | None:
        result = await self.db_session.execute(
            select(ChatReactionEntity).where(
                ChatReactionEntity.message_id == message_id, ChatReactionEntity.user_id == user_id
            )
        )
        return result.scalar_one_or_none()

    async def add_reaction(self, reaction: ChatReactionEntity) -> ChatReactionEntity:
        return await self._add(reaction)

    async def update_reaction(self, reaction: ChatReactionEntity) -> ChatReactionEntity:
        return await self._save(reaction)

    async def delete_reaction(self, reaction: ChatReactionEntity) -> None:
        await self._remove(reaction)

    async def reactions_for(self, message_ids: list[UUID]) -> list[ChatReactionEntity]:
        if not message_ids:
            return []
        result = await self.db_session.execute(
            select(ChatReactionEntity).where(ChatReactionEntity.message_id.in_(message_ids))
        )
        return list(result.scalars().all())
