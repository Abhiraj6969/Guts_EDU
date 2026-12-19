import asyncio
import socket
from contextlib import aclosing
from unittest.mock import AsyncMock

import pytest
from aiohttp import web

from app.providers import local


@pytest.mark.asyncio
async def test_owned_loopback_stream_success_cancel_and_recovery(monkeypatch):
    mode="ok"
    entered=asyncio.Event()
    resume=asyncio.Event()
    async def handler(request):
        if mode=="failure":
            return web.Response(status=503)
        stream=web.StreamResponse()
        await stream.prepare(request)
        await stream.write(b'{"message":{"content":"hello"}}\n')
        if mode=="slow":
            entered.set()
            await resume.wait()
        if mode!="truncated" and request.transport is not None and not request.transport.is_closing():
            await stream.write(b'{"done":true}\n')
        return stream
    app=web.Application()
    app.router.add_post("/api/chat",handler)
    runner=web.AppRunner(app)
    await runner.setup()
    site=web.TCPSite(runner,"127.0.0.1",0)
    await site.start()
    monkeypatch.setattr(local,"BASE",f"http://127.0.0.1:{runner.addresses[0][1]}")
    provider=local.Ollama()
    provider.runtime.ensure=AsyncMock()
    messages=[{"role":"user","content":"hello"}]
    try:
        assert await provider.answer(messages)=="hello"
        mode="slow"
        task=asyncio.create_task(provider.answer(messages))
        await asyncio.wait_for(entered.wait(),2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert not provider.slot.active
        resume.set()
        for mode in ("truncated","failure"):
            with pytest.raises(RuntimeError):
                await provider.answer(messages)
            assert not provider.slot.active
        mode="ok"
        async with aclosing(provider.stream(messages)) as stream:
            assert await anext(stream)=="hello"
        assert not provider.slot.active
        assert await provider.answer(messages)=="hello"
    finally:
        resume.set()
        await runner.cleanup()


@pytest.mark.asyncio
async def test_recover_before_dispatch_then_skip_health_probe(monkeypatch):
    calls = []

    async def reply(request):
        calls.append(await request.json())
        return web.Response(body=b'{"message":{"content":"ok"},"done":true,"load_duration":100000000}\n')

    app = web.Application()
    app.router.add_post("/api/chat", reply)
    runner = web.AppRunner(app)
    await runner.setup()
    with socket.socket() as endpoint:
        endpoint.bind(("127.0.0.1", 0))
        site = web.SockSite(runner, endpoint)
        monkeypatch.setattr(local, "BASE", f"http://127.0.0.1:{endpoint.getsockname()[1]}")
        provider = local.Ollama()

        async def start_service(client):
            await site.start()

        provider.runtime.ensure = AsyncMock(side_effect=start_service)
        try:
            for _ in range(2):
                assert await provider.answer([{"role": "user", "content": "hello"}]) == "ok"
            provider.runtime.ensure.assert_awaited_once()
            assert len(calls) == 2
            assert provider.latency["load_s"] == 0.1
        finally:
            await runner.cleanup()


@pytest.mark.asyncio
async def test_stalled_version_and_delayed_chat_headers(monkeypatch):
    release = asyncio.Event()
    delay_chat = False
    chats = 0

    async def version(request):
        await release.wait()
        return web.json_response({"version": "test"})

    async def chat(request):
        nonlocal chats
        chats += 1
        if delay_chat:
            await release.wait()
        return web.Response(body=b'{"message":{"content":"ready"},"done":true}\n')

    app = web.Application()
    app.router.add_get("/api/version", version)
    app.router.add_post("/api/chat", chat)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    monkeypatch.setattr(local, "BASE", f"http://127.0.0.1:{runner.addresses[0][1]}")
    provider = local.Ollama()
    messages = [{"role": "user", "content": "hello"}]
    try:
        # Reproduce the old preflight failure even though chat itself is healthy.
        async with local.httpx.AsyncClient(base_url=local.BASE, trust_env=False) as client:
            with pytest.raises(local.httpx.ReadTimeout):
                await provider.runtime.ensure(client)
        assert await provider.answer(messages) == "ready"

        timeout = local.aiohttp.ClientTimeout
        monkeypatch.setattr(local.aiohttp, "ClientTimeout", lambda **kw: timeout(**{**kw, "sock_read": 0.1}))
        delay_chat = True
        with pytest.raises(RuntimeError) as failure:
            await provider.answer(messages)
        assert isinstance(failure.value.__cause__, TimeoutError)
        assert not provider.slot.active
        assert chats == 2
        release.set()
        delay_chat = False
        assert await provider.answer(messages) == "ready"
        assert chats == 3
    finally:
        release.set()
        await runner.cleanup()
