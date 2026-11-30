import asyncio
from uuid import uuid4

import pytest
from fastapi import HTTPException
from starlette.requests import ClientDisconnect

from services.ai_limits import ChatStreamingResponse, acquire_chat_slot, release_chat_slot


def test_slot_is_per_account_and_reusable():
    user, other = uuid4(), uuid4()
    try:
        acquire_chat_slot(user)
        acquire_chat_slot(other)
        with pytest.raises(HTTPException) as rejected:
            acquire_chat_slot(user)
        assert rejected.value.status_code == 429
        release_chat_slot(user)
        acquire_chat_slot(user)
    finally:
        release_chat_slot(user)
        release_chat_slot(other)


@pytest.mark.parametrize("failure", [None, "headers", "body", "provider", "cancel"])
def test_stream_releases_slot_and_closes_provider(failure):
    async def check():
        user = uuid4()
        entered = asyncio.Event()
        closed = asyncio.Event()

        async def events():
            try:
                entered.set()
                yield "data: first\n\n"
                if failure == "provider":
                    raise RuntimeError("provider failed")
                if failure == "cancel":
                    await asyncio.Event().wait()
            finally:
                closed.set()

        async def send(message):
            if (failure == "headers" and message["type"] == "http.response.start") or (
                failure == "body" and message.get("body")
            ):
                raise OSError("client disconnected")

        async def receive():
            await asyncio.Event().wait()

        acquire_chat_slot(user)
        response = ChatStreamingResponse(events(), user)
        task = asyncio.create_task(response(
            {"type": "http", "asgi": {"spec_version": "2.4"}}, receive, send,
        ))
        try:
            if failure == "cancel":
                await entered.wait()
                with pytest.raises(HTTPException):
                    acquire_chat_slot(user)
                task.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await task
            elif failure in {"headers", "body"}:
                with pytest.raises(ClientDisconnect):
                    await task
            elif failure == "provider":
                with pytest.raises(RuntimeError, match="provider failed"):
                    await task
            else:
                await task
            if failure != "headers":
                assert closed.is_set()
            acquire_chat_slot(user)
        finally:
            release_chat_slot(user)

    asyncio.run(check())


def test_disconnect_message_closes_stream_and_releases_slot():
    async def check():
        user = uuid4()
        entered, closed = asyncio.Event(), asyncio.Event()

        async def events():
            try:
                entered.set()
                yield "data: first\n\n"
                await asyncio.Event().wait()
            finally:
                closed.set()

        async def receive():
            await entered.wait()
            return {"type": "http.disconnect"}

        async def send(message):
            pass

        acquire_chat_slot(user)
        try:
            await ChatStreamingResponse(events(), user)(
                {"type": "http", "asgi": {"spec_version": "2.3"}}, receive, send,
            )
            assert closed.is_set()
            acquire_chat_slot(user)
        finally:
            release_chat_slot(user)

    asyncio.run(check())
