"""Matched local desktop requests. Preparation and residency checks are outside the timed turn."""

import argparse
import asyncio
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
import psutil

from app.providers.desktop import LocalTeacher
from app.providers.runtime import BASE


TOPICS = ("gravity", "ice", "sound", "evaporation", "inertia", "a neuron weight",
          "a network bias", "photosynthesis", "density", "friction", "an input feature",
          "condensation", "electric current", "a training example", "generalization")


async def inventory(client):
    response = await client.get("/api/ps")
    response.raise_for_status()
    return [{k: model.get(k) for k in ("name", "size", "size_vram", "expires_at")}
            for model in response.json()["models"]]


async def prepare(client, teacher, warm):
    model = teacher.provider.model
    active = await inventory(client)
    if any(row["name"] != model for row in active):
        raise RuntimeError("A different model is active on the shared runtime")
    if bool(active) != warm:
        options = {"num_ctx": teacher.provider.context}
        if os.getenv("GUTS_CPU_ONLY", "1") == "1":
            options["num_gpu"] = 0
        response = await client.post("/api/generate", json={
            "model": model, "stream": False, "keep_alive": "30s" if warm else 0, "options": options,
        })
        response.raise_for_status()
    for _ in range(50):
        active = await inventory(client)
        if any(row["name"] != model for row in active):
            raise RuntimeError("A different model entered the shared runtime")
        if bool(active) == warm:
            return active
        await asyncio.sleep(0.1)
    raise RuntimeError("Requested residency could not be established")


async def run(path, pairs):
    teacher = LocalTeacher("qwen3:1.7b")
    dispatch = teacher.provider._open_chat
    async def observe(transport, payload):
        row["keep_alive"] = payload["keep_alive"]
        row["options"] = payload["options"]
        return await dispatch(transport, payload)
    teacher.provider._open_chat = observe
    with path.open("x", encoding="utf-8") as output:
        async with httpx.AsyncClient(base_url=BASE, trust_env=False, timeout=60) as client:
            for pair in range(pairs):
                for warm in ((False, True) if pair % 2 == 0 else (True, False)):
                    row = dict(pair=pair, warm=warm, model=teacher.provider.model,
                               topic=TOPICS[pair % len(TOPICS)], utc=datetime.now(timezone.utc).isoformat())
                    try:
                        row["before"] = await prepare(client, teacher, warm)
                        row["available_mib"] = psutil.virtual_memory().available // 2**20
                        teacher.history.clear()
                        start = time.perf_counter()
                        def visible(partial):
                            if any(c.isalnum() for c in partial):
                                row.setdefault("visible_s", time.perf_counter() - start)
                        teacher.on_partial = visible
                        row["answer"] = await teacher.ask_text("Give one short English sentence.",
                                                              "Explain " + row["topic"] + ".")
                        row["elapsed_s"] = time.perf_counter() - start
                        row.update(teacher.provider.latency)
                    except (RuntimeError, httpx.HTTPError) as exc:
                        row.update(error=str(exc), error_type=type(exc).__name__, cause=type(exc.__cause__).__name__)
                    finally:
                        try:
                            row["after"] = await inventory(client)
                        except httpx.HTTPError as exc:
                            row["after_error"] = type(exc).__name__
                        row["end_utc"] = datetime.now(timezone.utc).isoformat()
                        output.write(json.dumps(row) + "\n")
                        output.flush()
                    if "keep_alive" not in row and "error" in row:
                        raise RuntimeError("Preparation failed; see recorded trial")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--pairs", type=int, choices=range(1, 61), default=30)
    args = parser.parse_args()
    asyncio.run(run(args.path, args.pairs))
