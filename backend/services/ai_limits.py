"""Per-account stream admission; requires one backend process/replica."""

from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import HTTPException
from fastapi.responses import StreamingResponse

_in_flight: set[UUID] = set()


def acquire_chat_slot(profile_id: UUID) -> None:
    # No await between checking and adding: atomic within the server event loop.
    if profile_id in _in_flight:
        raise HTTPException(429, "An AI request is already running for your account.")
    _in_flight.add(profile_id)


def release_chat_slot(profile_id: UUID) -> None:
    _in_flight.discard(profile_id)


class ChatStreamingResponse(StreamingResponse):
    """Release even if sending headers fails before the iterator starts."""

    def __init__(self, events: AsyncIterator[str], profile_id: UUID):
        self.profile_id = profile_id
        super().__init__(
            events,
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    async def __call__(self, scope, receive, send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            try:
                await self.body_iterator.aclose()
            finally:
                release_chat_slot(self.profile_id)
