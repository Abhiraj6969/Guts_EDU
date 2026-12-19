"""Sentence-level generation and bounded audio delivery for streaming voice clients."""

import asyncio
from contextlib import aclosing
import re

BOUNDARY = re.compile(r"(?<=[.!?\u0964])\s+")


async def generate(provider, messages, on_sentence):
    parts = []
    pending = ""
    async with aclosing(provider.stream(messages)) as tokens:
        async for token in tokens:
            parts.append(token)
            pending += token
            while match := BOUNDARY.search(pending):
                sentence = pending[: match.start()].strip()
                pending = pending[match.end() :]
                if sentence:
                    await on_sentence(sentence)
    if pending.strip():
        await on_sentence(pending.strip())
    result = "".join(parts).strip()
    if not result:
        raise RuntimeError("Empty local reply")
    return result


async def speak_stream(ws, synth, turn, make_reply):
    queue = asyncio.Queue(maxsize=4)
    streamed = False

    async def enqueue(sentence):
        nonlocal streamed
        streamed = True
        await queue.put(sentence)

    async def deliver():
        while (sentence := await queue.get()) is not None:
            clip = await asyncio.to_thread(synth.wav, sentence)
            await ws.send_json({"turn": turn, "segment": sentence, "audio": bool(clip)})
            if clip:
                await ws.send_bytes(clip)

    async def generate_reply():
        result = await make_reply(enqueue)
        if not streamed:
            for sentence in BOUNDARY.split(result["answer"]):
                if sentence.strip():
                    await enqueue(sentence)
        await queue.put(None)
        return result

    generation = asyncio.create_task(generate_reply())
    playback = asyncio.create_task(deliver())
    try:
        result, _ = await asyncio.gather(generation, playback)
        await ws.send_json(result)
    finally:
        for task in (generation, playback):
            task.cancel()
        await asyncio.gather(generation, playback, return_exceptions=True)
