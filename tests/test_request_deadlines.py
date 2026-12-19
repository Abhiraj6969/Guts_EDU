import asyncio
import time

import pytest
from aiohttp import web

from app.providers import local


@pytest.mark.asyncio
async def test_notes_preemption_is_bounded(monkeypatch):
    provider = local.Ollama()
    attempted = []

    async def interrupted(messages, schema):
        attempted.append(schema)
        yield "incomplete"
        raise local.BackgroundInterrupted

    monkeypatch.setattr(provider, "stream", interrupted)
    with pytest.raises(RuntimeError, match="paused"):
        await provider.answer([], {"type": "object"})
    assert len(attempted) == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("stage", ["queue", "first response", "stream inactivity", "overall request"])
async def test_deadline_releases_slot_without_duplicate_dispatch(monkeypatch, stage):
    calls = []
    release = asyncio.Event()

    async def handler(request):
        calls.append(await request.json())
        response = web.StreamResponse()
        await response.prepare(request)
        if not release.is_set():
            if stage != "first response":
                await response.write(b'{"message":{"content":"part"}}\n')
            await release.wait()
        if request.transport and not request.transport.is_closing():
            await response.write(b'{"message":{"content":"ready"},"done":true}\n')
        return response

    app = web.Application()
    app.router.add_post("/api/chat", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    monkeypatch.setattr(local, "BASE", f"http://127.0.0.1:{runner.addresses[0][1]}")
    provider = local.Ollama()
    setting = {"queue": "queue_timeout", "first response": "first_timeout",
               "stream inactivity": "idle_timeout", "overall request": "total_timeout"}[stage]
    messages = [{"role": "user", "content": "question"}]

    async def check():
        setattr(provider, setting, 0.2)
        start = time.perf_counter()
        with pytest.raises(local.RequestTimeout, match=stage):
            await asyncio.wait_for(provider.answer(messages), 3)
        print(stage, "deadline elapsed", round(time.perf_counter() - start, 3))
        assert not provider.slot.waiters
        assert len(calls) == (0 if stage == "queue" else 1)

    try:
        if stage == "queue":
            async with provider.slot.use(0):
                await check()
                assert provider.slot.active
        else:
            await check()
        assert not provider.slot.active and not provider.lease.busy
        release.set()
        setattr(provider, setting, 5)
        assert await provider.answer(messages) == "ready"
    finally:
        release.set()
        await runner.cleanup()
