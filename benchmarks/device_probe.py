"""Small matched CPU, automatic and partial-offload probe using the local desktop provider."""

import asyncio
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
import psutil

from app.providers.desktop import LocalTeacher
from app.providers.runtime import BASE
from benchmarks.residency import inventory, prepare


def sample():
    result = subprocess.run(
        ["nvidia-smi", "--query-gpu=memory.used,utilization.gpu", "--format=csv,noheader,nounits"],
        capture_output=True, text=True, timeout=3, check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    used, utilization = map(int, result.stdout.splitlines()[0].split(","))
    return dict(vram_mib=used, gpu_percent=utilization, available_mib=psutil.virtual_memory().available // 2**20)


async def run(path):
    teacher = LocalTeacher("qwen3:1.7b")
    original = teacher.provider._open_chat

    async def dispatch(transport, payload):
        if layers is None:
            payload["options"].pop("num_gpu", None)
        else:
            payload["options"]["num_gpu"] = layers
        payload["keep_alive"] = "30s"
        row["options"] = payload["options"]
        return await original(transport, payload)

    teacher.provider._open_chat = dispatch
    with path.open("x", encoding="utf8") as log:
        async with httpx.AsyncClient(base_url=BASE, trust_env=False, timeout=60) as client:
            for layers in (0, None, 8):
                await prepare(client, teacher, False)
                for topic in ("gravity", "ice", "sound"):
                    teacher.history.clear()
                    row = dict(topic=topic, requested_layers=layers, before=await inventory(client),
                               samples=[], utc=datetime.now(timezone.utc).isoformat())
                    started = time.perf_counter()

                    def visible(text):
                        if any(c.isalnum() for c in text):
                            row.setdefault("visible_s", time.perf_counter() - started)

                    teacher.on_partial = visible
                    job = asyncio.create_task(teacher.ask_text("Give one short English sentence.", f"Explain {topic}."))
                    try:
                        while not job.done():
                            row["samples"].append(await asyncio.to_thread(sample))
                            await asyncio.wait([job], timeout=0.5)
                        row["answer"] = await job
                        row.update(teacher.provider.latency)
                        if row["generation_s"]:
                            row["tokens_s"] = row["output_tokens"] / row["generation_s"]
                    except (RuntimeError, subprocess.SubprocessError, OSError) as exc:
                        row["error"] = str(exc)
                    finally:
                        job.cancel()
                        await asyncio.gather(job, return_exceptions=True)
                        row["after"] = await inventory(client)
                        log.write(json.dumps(row) + "\n")
                        log.flush()
                    if "error" in row:
                        break


if __name__ == "__main__":
    asyncio.run(run(Path(sys.argv[1])))
