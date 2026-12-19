from types import SimpleNamespace

import pytest
from aiohttp import web

from app.providers import local
from app.providers.desktop import LocalTeacher


@pytest.mark.asyncio
@pytest.mark.parametrize("scenario", ["success", "low_memory", "absent", "disabled", "failed_alternate"])
async def test_desktop_local_model_recovery(monkeypatch, scenario):
    requests = []
    primary = "qwen3:1.7b"
    alternate = "qwen3:4b"
    tags_calls = []

    async def chat(request):
        payload = await request.json()
        requests.append(payload)
        if payload["model"] == primary:
            return web.json_response({"error": "model missing"}, status=404)
        if scenario == "failed_alternate":
            return web.Response(status=503)
        return web.Response(body=b'{"message":{"content":"Ready."},"done":true}\n')

    async def tags(request):
        tags_calls.append(1)
        return web.json_response({"models": [] if scenario == "absent" else [{"name": alternate}]})

    app = web.Application()
    app.router.add_post("/api/chat", chat)
    app.router.add_get("/api/tags", tags)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    monkeypatch.setattr(local, "BASE", f"http://127.0.0.1:{runner.addresses[0][1]}")
    monkeypatch.setenv("GUTS_LOCAL_FALLBACK", "0" if scenario == "disabled" else "1")
    monkeypatch.setattr(local.psutil, "virtual_memory", lambda: SimpleNamespace(
        available=(1 if scenario == "low_memory" else 8) * 1024**3))
    teacher = LocalTeacher(primary)
    try:
        if scenario == "success":
            assert await teacher.ask_text("Tutor", "First question") == "Ready."
            assert requests[0]["messages"] == requests[1]["messages"]
            assert await teacher.ask_text("Tutor", "Second question") == "Ready."
            assert [r["model"] for r in requests] == [primary, alternate, alternate]
            assert requests[-1]["messages"][-2]["content"] == "Ready."
            assert teacher.provider.last_recovery["to"] == alternate
        else:
            with pytest.raises(RuntimeError):
                await teacher.ask_text("Tutor", "First question")
            assert len(requests) == (2 if scenario == "failed_alternate" else 1)
            assert teacher.provider.selected_model == primary
            assert not teacher.history
            if scenario == "failed_alternate":
                assert teacher.provider.cooldown(alternate) > 0
                with pytest.raises(RuntimeError):
                    await teacher.ask_text("Tutor", "Next question")
                assert [r["model"] for r in requests] == [primary, alternate, primary]
        assert len(tags_calls) == {"disabled": 0, "failed_alternate": 2}.get(scenario, 1)
        assert not teacher.provider.slot.active
    finally:
        await runner.cleanup()
