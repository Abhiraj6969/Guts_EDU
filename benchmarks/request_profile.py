"""Record individual local desktop requests, including failures and runtime residency."""

import argparse
import asyncio
import hashlib
import json
import os
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
import psutil

from app.providers.desktop import LocalTeacher
from app.providers.runtime import BASE


async def run(model, rounds):
    teacher = LocalTeacher(model)
    source = Path(__file__).resolve().parents[1] / "app/providers/local.py"
    async with httpx.AsyncClient(base_url=BASE, trust_env=False, timeout=5) as client:
        for trial in range(rounds):
            for topic in ("gravity", "ice", "sound"):
                teacher.history.clear()
                provider = teacher.provider
                row = dict(model=model, round=trial, topic=topic, date=datetime.now(timezone.utc).isoformat(),
                           source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                           platform=platform.platform(), cpu_only=os.getenv("GUTS_CPU_ONLY", "1"),
                           context=provider.context, max_output=provider.max_output,
                           available_ram_mib=psutil.virtual_memory().available // 2**20)
                try:
                    status = await client.get("/api/ps")
                    status.raise_for_status()
                    row["resident_before"] = [m["name"] for m in status.json()["models"]]
                except httpx.HTTPError as error:
                    row["residency_error"] = type(error).__name__
                start = time.perf_counter()
                def visible(value):
                    if value.strip() and "visible_s" not in row:
                        row["visible_s"] = time.perf_counter() - start
                teacher.on_partial = visible
                try:
                    row["answer"] = await teacher.ask_text("Give one short English sentence.", f"Explain {topic}.")
                    row.update(provider.latency)
                except RuntimeError as error:
                    row["error"] = str(error)
                    row["cause"] = type(error.__cause__).__name__
                row["elapsed_s"] = time.perf_counter() - start
                print(json.dumps(row, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="qwen3:1.7b")
    parser.add_argument("--rounds", type=int, choices=range(1, 11), default=2)
    args = parser.parse_args()
    asyncio.run(run(args.model, args.rounds))
