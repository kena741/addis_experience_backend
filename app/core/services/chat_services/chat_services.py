from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.core.domain.booking.protocols import BookingRepositoryInterface
from app.core.domain.chat.entities import (
    ChatMessageEntity,
    ChatParticipantEntity,
    ChatReactionEntity,
    ChatThreadEntity,
)
from app.core.domain.chat.protocols import ChatRepositoryInterface
from app.core.domain.commons.entities import utcnow
from app.core.domain.commons.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.core.domain.experience.protocols import ExperienceRepositoryInterface
from app.core.domain.provider.protocols import ProviderRepositoryInterface
from app.core.domain.user.entities import UserEntity
from app.core.domain.user.protocols import UserRepositoryInterface
from app.core.services.chat_services.schemas import (
    MessageCreateSchema,
    MessageOutputSchema,
    ReplyPreviewSchema,
    ThreadOutputSchema,
    ThreadStartSchema,
    ThreadStateSchema,
)


@dataclass
class ChatRepos:
    chats: ChatRepositoryInterface
    users: UserRepositoryInterface
    providers: ProviderRepositoryInterface
    experiences: ExperienceRepositoryInterface
    bookings: BookingRepositoryInterface


def _visible_after(p: ChatParticipantEntity) -> datetime | None:
    return p.cleared_at


def _read_after(p: ChatParticipantEntity) -> datetime | None:
    marks = [m for m in (p.last_read_at, p.cleared_at) if m]
    return max(marks) if marks else None


def _preview(m: ChatMessageEntity) -> str:
    return "Voice message" if m.voice_url else m.text


async def _messages_out(
    repos: ChatRepos, messages: list[ChatMessageEntity], viewer: UserEntity
) -> list[MessageOutputSchema]:
    reactions = await repos.chats.reactions_for([m.id for m in messages])
    by_message: dict[UUID, list[ChatReactionEntity]] = {}
    for r in reactions:
        by_message.setdefault(r.message_id, []).append(r)
    reply_ids = {m.reply_to_id for m in messages if m.reply_to_id}
    known = {m.id: m for m in messages}
    replies: dict[UUID, ChatMessageEntity] = {}
    for rid in reply_ids:
        found = known.get(rid) or await repos.chats.get_message(rid)
        if found:
            replies[rid] = found
    outputs = []
    for m in messages:
        mine_reaction = next((r.emoji for r in by_message.get(m.id, []) if r.user_id == viewer.id), None)
        reply = replies.get(m.reply_to_id) if m.reply_to_id else None
        outputs.append(
            MessageOutputSchema(
                id=m.id,
                thread_id=m.thread_id,
                sender_id=m.sender_id,
                mine=m.sender_id == viewer.id,
                text=m.text,
                voice_url=m.voice_url,
                voice_seconds=m.voice_seconds,
                is_voice=bool(m.voice_url),
                preview=_preview(m),
                reply_to=ReplyPreviewSchema(id=reply.id, preview=_preview(reply), mine=reply.sender_id == viewer.id)
                if reply
                else None,
                edited=m.edited,
                reactions=dict(Counter(r.emoji for r in by_message.get(m.id, []))),
                my_reaction=mine_reaction,
                created_at=m.created_at,
            )
        )
    return outputs


async def _thread_out(
    repos: ChatRepos, thread: ChatThreadEntity, participant: ChatParticipantEntity, viewer: UserEntity
) -> ThreadOutputSchema:
    provider = await repos.providers.get_by_id(thread.provider_id)
    if viewer.id == thread.customer_id:
        name = provider.name if provider else "Host"
        avatar = provider.logo_url if provider else None
        verified = bool(provider and provider.verified)
    else:
        customer = await repos.users.find_by_id(thread.customer_id)
        name = customer.full_name if customer else "Guest"
        avatar = customer.avatar_url if customer else None
        verified = False
    experience = await repos.experiences.get_by_id(thread.experience_id) if thread.experience_id else None

    last = await repos.chats.last_message(thread.id, after=_visible_after(participant))
    pinned = None
    if thread.pinned_message_id:
        pinned_entity = await repos.chats.get_message(thread.pinned_message_id)
        if pinned_entity and (not participant.cleared_at or pinned_entity.created_at > participant.cleared_at):
            pinned = pinned_entity
    rendered = await _messages_out(repos, [m for m in (last, pinned) if m], viewer)
    by_id = {m.id: m for m in rendered}
    return ThreadOutputSchema(
        id=thread.id,
        name=name,
        avatar_url=avatar,
        verified=verified,
        provider_id=thread.provider_id,
        customer_id=thread.customer_id,
        experience_id=thread.experience_id,
        service_name=experience.name if experience else None,
        last_message=by_id.get(last.id) if last else None,
        pinned_message=by_id.get(pinned.id) if pinned else None,
        unread=await repos.chats.count_unread(thread.id, viewer.id, after=_read_after(participant)),
        muted=participant.muted,
        archived=participant.archived,
        last_message_at=thread.last_message_at,
    )


async def _access(repos: ChatRepos, thread_id: UUID, user: UserEntity) -> tuple[ChatThreadEntity, ChatParticipantEntity]:
    thread = await repos.chats.get_thread(thread_id)
    participant = await repos.chats.get_participant(thread_id, user.id) if thread else None
    if not thread or not participant:
        raise NotFoundError("Conversation not found")
    return thread, participant


# ---- threads ----
async def start_thread(repos: ChatRepos, user: UserEntity, data: ThreadStartSchema) -> ThreadOutputSchema:
    experience_id = data.experience_id
    if data.booking_id:
        booking = await repos.bookings.get_by_id(data.booking_id)
        if not booking:
            raise NotFoundError("Booking not found")
        provider = await repos.providers.get_by_id(booking.provider_id)
        if not provider or user.id not in {booking.customer_id, provider.user_id}:
            raise NotFoundError("Booking not found")
        customer_id, experience_id = booking.customer_id, booking.experience_id
    else:
        provider_id = data.provider_id
        if experience_id:
            experience = await repos.experiences.get_by_id(experience_id)
            if not experience:
                raise NotFoundError("Experience not found")
            if provider_id and provider_id != experience.provider_id:
                raise ValidationError("This experience belongs to another provider")
            provider_id = experience.provider_id
        provider = await repos.providers.get_by_id(provider_id) if provider_id else None
        if not provider or not provider.is_active:
            raise NotFoundError("Provider not found")
        if provider.user_id == user.id:
            raise ValidationError("Hosts start conversations from a booking")
        customer_id = user.id

    thread = await repos.chats.find_thread(customer_id, provider.id, experience_id)
    if not thread:
        thread = await repos.chats.create_thread(
            ChatThreadEntity(
                customer_id=customer_id,
                provider_id=provider.id,
                provider_user_id=provider.user_id,
                experience_id=experience_id,
            )
        )
        for member in (customer_id, provider.user_id):
            await repos.chats.add_participant(ChatParticipantEntity(thread_id=thread.id, user_id=member))
    participant = await repos.chats.get_participant(thread.id, user.id)
    if participant and participant.archived:
        participant.archived = False
        await repos.chats.update_participant(participant)
    return await _thread_out(repos, thread, participant, user)


async def list_threads(repos: ChatRepos, user: UserEntity, *, archived: bool | None) -> list[ThreadOutputSchema]:
    outputs = []
    for thread, participant in await repos.chats.list_threads_for_user(user.id):
        if archived is not None and participant.archived != archived:
            continue
        outputs.append(await _thread_out(repos, thread, participant, user))
    return outputs


async def get_thread(repos: ChatRepos, user: UserEntity, thread_id: UUID) -> ThreadOutputSchema:
    thread, participant = await _access(repos, thread_id, user)
    return await _thread_out(repos, thread, participant, user)


async def update_state(
    repos: ChatRepos, user: UserEntity, thread_id: UUID, data: ThreadStateSchema
) -> ThreadOutputSchema:
    thread, participant = await _access(repos, thread_id, user)
    for key, value in data.model_dump(exclude_none=True).items():
        setattr(participant, key, value)
    await repos.chats.update_participant(participant)
    return await _thread_out(repos, thread, participant, user)


async def mark_read(repos: ChatRepos, user: UserEntity, thread_id: UUID) -> None:
    _, participant = await _access(repos, thread_id, user)
    participant.last_read_at = utcnow()
    await repos.chats.update_participant(participant)


async def clear(repos: ChatRepos, user: UserEntity, thread_id: UUID, *, hide: bool) -> None:
    """Clear history for this user only; the other side keeps theirs."""
    _, participant = await _access(repos, thread_id, user)
    participant.cleared_at = utcnow()
    if hide:
        participant.archived = True
    await repos.chats.update_participant(participant)


async def set_pin(repos: ChatRepos, user: UserEntity, thread_id: UUID, message_id: UUID | None) -> ThreadOutputSchema:
    thread, participant = await _access(repos, thread_id, user)
    if message_id:
        message = await repos.chats.get_message(message_id)
        if not message or message.thread_id != thread.id:
            raise NotFoundError("Message not found")
    thread.pinned_message_id = message_id
    await repos.chats.update_thread(thread)
    return await _thread_out(repos, thread, participant, user)


# ---- messages ----
async def list_messages(
    repos: ChatRepos,
    user: UserEntity,
    thread_id: UUID,
    *,
    after: datetime | None,
    before: datetime | None,
    limit: int,
) -> list[MessageOutputSchema]:
    _, participant = await _access(repos, thread_id, user)
    floor = participant.cleared_at
    if floor and (after is None or after < floor):
        after = floor
    messages = await repos.chats.list_messages(thread_id, after=after, before=before, limit=limit)
    return await _messages_out(repos, messages, user)


async def send_message(
    repos: ChatRepos, user: UserEntity, thread_id: UUID, data: MessageCreateSchema
) -> MessageOutputSchema:
    thread, participant = await _access(repos, thread_id, user)
    if data.reply_to_id:
        target = await repos.chats.get_message(data.reply_to_id)
        if not target or target.thread_id != thread.id:
            raise ValidationError("You can only reply to a message in this conversation")
    message = await repos.chats.add_message(
        ChatMessageEntity(
            thread_id=thread.id,
            sender_id=user.id,
            text=data.text.strip(),
            voice_url=data.voice_url,
            voice_seconds=data.voice_seconds,
            reply_to_id=data.reply_to_id,
        )
    )
    thread.last_message_at = message.created_at
    await repos.chats.update_thread(thread)
    participant.last_read_at = message.created_at
    await repos.chats.update_participant(participant)
    # A new message brings an archived conversation back for the other side.
    for other in await repos.chats.get_participants(thread.id):
        if other.user_id != user.id and other.archived:
            other.archived = False
            await repos.chats.update_participant(other)
    return (await _messages_out(repos, [message], user))[0]


async def _own_message(repos: ChatRepos, user: UserEntity, message_id: UUID) -> ChatMessageEntity:
    message = await repos.chats.get_message(message_id)
    if not message or not await repos.chats.get_participant(message.thread_id, user.id):
        raise NotFoundError("Message not found")
    return message


async def edit_message(repos: ChatRepos, user: UserEntity, message_id: UUID, text: str) -> MessageOutputSchema:
    message = await _own_message(repos, user, message_id)
    if message.sender_id != user.id:
        raise ForbiddenError("You can only edit your own messages")
    if message.voice_url:
        raise ValidationError("Voice messages cannot be edited")
    message.text = text.strip()
    message.edited = True
    await repos.chats.update_message(message)
    return (await _messages_out(repos, [message], user))[0]


async def delete_message(repos: ChatRepos, user: UserEntity, message_id: UUID) -> None:
    message = await _own_message(repos, user, message_id)
    if message.sender_id != user.id:
        raise ForbiddenError("You can only delete your own messages")
    thread = await repos.chats.get_thread(message.thread_id)
    if thread and thread.pinned_message_id == message.id:
        thread.pinned_message_id = None
        await repos.chats.update_thread(thread)
    await repos.chats.delete_message(message)


async def react(repos: ChatRepos, user: UserEntity, message_id: UUID, emoji: str) -> MessageOutputSchema:
    """Same emoji again removes the reaction; a different one replaces it."""
    message = await _own_message(repos, user, message_id)
    existing = await repos.chats.get_reaction(message.id, user.id)
    if existing and existing.emoji == emoji:
        await repos.chats.delete_reaction(existing)
    elif existing:
        existing.emoji = emoji
        await repos.chats.update_reaction(existing)
    else:
        await repos.chats.add_reaction(ChatReactionEntity(message_id=message.id, user_id=user.id, emoji=emoji))
    return (await _messages_out(repos, [message], user))[0]
