"""Synthetic repeated voice turns using isolated memory. No physical input or speaker."""

import asyncio
import json
import os
import secrets
import sys
import tempfile
import time
from pathlib import Path

import httpx

from app import main as api
from app.voice.synthesis import Synthesizer
from core.config import get_data_dir


async def exercise(minutes):
    speech = Synthesizer(get_data_dir() / "voices")
    token = secrets.token_urlsafe(32)
    os.environ["GUTS_API_ACCOUNTS"] = json.dumps({"soak": token})
    start = time.perf_counter()
    end = start + minutes * 60
    with tempfile.TemporaryDirectory() as folder:
        api.config.data_dir = Path(folder)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api.app),
            base_url="http://test",
            headers={"Authorization": "Bearer " + token},
        ) as client:
            turns = 0
            previous = start
            max_gap = 0.0
            while time.perf_counter() < end:
                audio = await asyncio.to_thread(speech.wav, "What is density?")
                query = await asyncio.to_thread(api.recognizer.transcribe, audio, "en")
                result = await client.post("/api/v1/chat", json={"question": query})
                result.raise_for_status()
                assert "mass" in result.json()["answer"].lower()
                assert await asyncio.to_thread(speech.wav, result.json()["answer"])
                now = time.perf_counter()
                max_gap = max(max_gap, now - previous)
                previous = now
                turns += 1
                print(
                    json.dumps({"turns": turns, "elapsed_s": round(time.perf_counter() - start, 2)}),
                    flush=True,
                )
                await asyncio.sleep(max(0, min(20, end - time.perf_counter())))
            max_gap = max(max_gap, time.perf_counter() - previous)
            if max_gap > 60 or turns < minutes:
                raise RuntimeError(f"Interrupted workload: {turns} turns, maximum gap {max_gap:.1f}s")
            stored = (await client.get("/api/v1/memory")).json()["turns"]
            assert len(stored) == turns
    print(
        json.dumps(
            {
                "max_gap_s": max_gap,
                "completed_minutes": minutes,
                "turns": turns,
                "elapsed_s": time.perf_counter() - start,
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    asyncio.run(exercise(float(sys.argv[1]) if len(sys.argv) > 1 else 30))
