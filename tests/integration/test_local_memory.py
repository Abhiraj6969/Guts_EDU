import asyncio
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest

from app import main as api


@pytest.mark.asyncio
async def test_concurrent_replay_and_memory_corrections(tmp_path, monkeypatch):
    monkeypatch.setenv("GUTS_API_ACCOUNTS", '{"student":"private-key"}')
    monkeypatch.setattr(api.config, "data_dir", tmp_path)
    replies = AsyncMock(return_value="A concise explanation.")
    monkeypatch.setattr(api.provider, "answer", replies)
    headers = {"Authorization": "Bearer private-key"}
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api.app), base_url="http://test", headers=headers
    ) as client:
        body = {"question": "Explain the lesson", "request_id": str(uuid4())}
        results = await asyncio.gather(*[client.post("/api/v1/chat", json=body) for _ in range(5)])
        assert all(r.status_code == 200 for r in results)
        assert replies.await_count == 1
        await client.post("/api/v1/chat", json={"question": "My learning goal is to study fractions"})
        entries = (await client.get("/api/v1/memory")).json()["memories"]
        assert len(entries) == 1 and entries[0]["kind"] == "goal"
        url = "/api/v1/memory/entries/" + entries[0]["id"]
        assert (await client.put(url, json={"kind": "goal", "content": "study geometry"})).status_code == 200
        await client.post("/api/v1/chat", json={"question": "What is my learning goal?"})
        assert "study geometry" in replies.call_args.args[0][-1]["content"]
        assert (await client.delete(url)).status_code == 200
        assert (await client.get("/api/v1/memory")).json()["memories"] == []


@pytest.mark.asyncio
async def test_simulated_provider_outages_recover_locally():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api.app), base_url="http://test"
    ) as client:
        for failure in ("429", "503", "offline"):
            result = (await client.get("/demo/resilience/" + failure)).json()
            assert result["route"] == "Local definition" and "mass" in result["answer"]
            assert result["calls"] == (1 if failure == "429" else 2)
