import asyncio
from unittest.mock import MagicMock

import pytest

from app.voice.session import run_session


@pytest.mark.asyncio
async def test_voice_turn_replaced_before_the_obsolete_answer_is_sent():
    class Socket:
        query_params = {}

        def __init__(self):
            self.inbox = asyncio.Queue()
            self.outbox = asyncio.Queue()

        async def receive(self):
            return await self.inbox.get()

        async def send_json(self, data):
            await self.outbox.put(data)

    ws = Socket()
    blocked = asyncio.Event()
    cancelled = asyncio.Event()

    async def reply(text, user, turn):
        if text == "first":
            blocked.set()
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()
        return {"answer": text}

    recognizer = MagicMock()
    recognizer.transcribe.side_effect = lambda raw, language: raw.decode()
    states = []
    task = asyncio.create_task(
        run_session(ws, "learner", recognizer, reply, lambda _, s: states.append(s), None)
    )
    await ws.inbox.put({"type": "websocket.receive", "bytes": b"first"})
    await asyncio.wait_for(blocked.wait(), 2)
    assert (await ws.outbox.get())["final"] == "first"
    await ws.inbox.put({"type": "websocket.receive", "bytes": b"second"})
    await asyncio.wait_for(cancelled.wait(), 2)
    assert (await asyncio.wait_for(ws.outbox.get(), 2))["final"] == "second"
    assert (await ws.outbox.get()) == {"answer": "second"}
    await ws.inbox.put({"type": "websocket.disconnect"})
    await task
    assert "INTERRUPTED" in states
