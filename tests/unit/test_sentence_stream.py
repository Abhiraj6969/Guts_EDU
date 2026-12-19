import asyncio
from types import SimpleNamespace

import pytest

from app.voice.stream import generate, speak_stream


@pytest.mark.asyncio
async def test_first_clip_precedes_completion_and_final_follows_audio():
    first_audio = asyncio.Event()

    async def tokens(messages):
        yield "First sentence. "
        await asyncio.wait_for(first_audio.wait(), 2)
        yield "Second sentence."

    sent = []

    async def binary(data):
        sent.append(data)
        first_audio.set()

    async def json_message(data):
        sent.append(data)

    ws = SimpleNamespace(send_bytes=binary, send_json=json_message)
    synth = SimpleNamespace(wav=lambda s: s.encode())

    async def make_reply(publish):
        reply = await generate(SimpleNamespace(stream=tokens), [], publish)
        return {"answer": reply}

    await speak_stream(ws, synth, "turn", make_reply)
    assert sent == [
        {"turn": "turn", "segment": "First sentence.", "audio": True},
        b"First sentence.",
        {"turn": "turn", "segment": "Second sentence.", "audio": True},
        b"Second sentence.",
        {"answer": "First sentence. Second sentence."},
    ]
