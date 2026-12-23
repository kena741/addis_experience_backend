from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Query, status
from pydantic import BaseModel

from app.api.v1.dependency import ChatReposDep, CurrentUser
from app.core.services.chat_services import chat_services as chat_svc
from app.core.services.chat_services.schemas import (
    MessageCreateSchema,
    MessageEditSchema,
    MessageOutputSchema,
    ReactionSchema,
    ThreadOutputSchema,
    ThreadStartSchema,
    ThreadStateSchema,
)

chat_router = APIRouter(prefix="/chats", tags=["chats"])


class PinSchema(BaseModel):
    message_id: UUID | None = None


@chat_router.post("", response_model=ThreadOutputSchema)
async def start_thread(data: ThreadStartSchema, user: CurrentUser, repos: ChatReposDep):
    """Open (or reuse) the conversation with a host, about an experience or a booking."""
    return await chat_svc.start_thread(repos, user, data)


@chat_router.get("", response_model=list[ThreadOutputSchema])
async def list_threads(user: CurrentUser, repos: ChatReposDep, archived: bool | None = False):
    """archived=false (default) is the inbox, archived=true the archive."""
    return await chat_svc.list_threads(repos, user, archived=archived)


@chat_router.get("/{thread_id}", response_model=ThreadOutputSchema)
async def get_thread(thread_id: UUID, user: CurrentUser, repos: ChatReposDep):
    return await chat_svc.get_thread(repos, user, thread_id)


@chat_router.patch("/{thread_id}", response_model=ThreadOutputSchema)
async def update_thread(thread_id: UUID, data: ThreadStateSchema, user: CurrentUser, repos: ChatReposDep):
    return await chat_svc.update_state(repos, user, thread_id, data)


@chat_router.post("/{thread_id}/read", status_code=status.HTTP_204_NO_CONTENT)
async def mark_read(thread_id: UUID, user: CurrentUser, repos: ChatReposDep) -> None:
    await chat_svc.mark_read(repos, user, thread_id)


@chat_router.post("/{thread_id}/clear", status_code=status.HTTP_204_NO_CONTENT)
async def clear_thread(thread_id: UUID, user: CurrentUser, repos: ChatReposDep) -> None:
    await chat_svc.clear(repos, user, thread_id, hide=False)


@chat_router.delete("/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_thread(thread_id: UUID, user: CurrentUser, repos: ChatReposDep) -> None:
    """Removes the conversation from your inbox only."""
    await chat_svc.clear(repos, user, thread_id, hide=True)


@chat_router.put("/{thread_id}/pin", response_model=ThreadOutputSchema)
async def pin_message(thread_id: UUID, data: PinSchema, user: CurrentUser, repos: ChatReposDep):
    return await chat_svc.set_pin(repos, user, thread_id, data.message_id)


@chat_router.get("/{thread_id}/messages", response_model=list[MessageOutputSchema])
async def list_messages(
    thread_id: UUID,
    user: CurrentUser,
    repos: ChatReposDep,
    after: datetime | None = None,
    before: datetime | None = None,
    limit: int = Query(default=50, ge=1, le=200),
):
    """Oldest first. Poll with ?after=<last created_at> for new messages."""
    return await chat_svc.list_messages(repos, user, thread_id, after=after, before=before, limit=limit)


@chat_router.post("/{thread_id}/messages", response_model=MessageOutputSchema, status_code=status.HTTP_201_CREATED)
async def send_message(thread_id: UUID, data: MessageCreateSchema, user: CurrentUser, repos: ChatReposDep):
    return await chat_svc.send_message(repos, user, thread_id, data)


@chat_router.patch("/messages/{message_id}", response_model=MessageOutputSchema)
async def edit_message(message_id: UUID, data: MessageEditSchema, user: CurrentUser, repos: ChatReposDep):
    return await chat_svc.edit_message(repos, user, message_id, data.text)


@chat_router.delete("/messages/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_message(message_id: UUID, user: CurrentUser, repos: ChatReposDep) -> None:
    await chat_svc.delete_message(repos, user, message_id)


@chat_router.post("/messages/{message_id}/reactions", response_model=MessageOutputSchema)
async def react(message_id: UUID, data: ReactionSchema, user: CurrentUser, repos: ChatReposDep):
    """Toggle: the same emoji again removes it."""
    return await chat_svc.react(repos, user, message_id, data.emoji)
