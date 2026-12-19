"""Bounded matched local replay with no devices or external services."""
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import httpx
import psutil
from app.providers.desktop import LocalTeacher
from app.providers.runtime import BASE
from benchmarks.residency import inventory, prepare
from benchmarks.lease_probe import awake_seconds

root = Path("docs/test-runs/phase2-classroom")
question = next(line[5:] for line in (root/"conversation.txt").read_text(encoding="utf8").splitlines()
                if line.startswith("You: I think a neural network memorizes"))
passages = (root/"conversation.txt").read_text(encoding="utf8").split("Local model unavailable. From your notes:\n")[-1].split("\nYou:")[0].strip()


def sample():
    ram = psutil.virtual_memory()
    try:
        gpu = subprocess.check_output(["nvidia-smi","--query-gpu=utilization.gpu,memory.free",
                                       "--format=csv,noheader,nounits"],timeout=3,text=True).strip()
    except (OSError, subprocess.SubprocessError):
        gpu = None
    return dict(available_mib=ram.available//2**20,cpu=psutil.cpu_percent(),gpu_pct_free_mib=gpu)


async def run(path, cases):
    async with httpx.AsyncClient(base_url=BASE, trust_env=False, timeout=60) as client:
        teacher = LocalTeacher("qwen3:1.7b")
        provider = teacher.provider
        for case in cases:
            row = dict(case=case, question=question)
            job = None
            try:
                os.environ["GUTS_CPU_ONLY"] = "1" if case.startswith("cpu") else "0"
                if case.endswith("cold"):
                    await prepare(client, teacher, False)
                elif case.endswith("warm"):
                    await prepare(client, teacher, True)
                if case == "index":
                    from app.retrieval.documents import embeddings
                    job = asyncio.create_task(asyncio.to_thread(embeddings, [p for p in passages.split("\n\n") if p.strip()]))
                elif case == "voice":
                    from app.voice.synthesis import Synthesizer
                    from core.config import get_data_dir
                    job = asyncio.create_task(asyncio.to_thread(Synthesizer(get_data_dir()/"voices").wav, question))
                elif case == "notes":
                    job = asyncio.create_task(teacher.chapter_notes("Basic optics", "", "English"))
                if job:
                    await asyncio.sleep(.25)
                row["before"] = await inventory(client)
                row["resources"] = await asyncio.to_thread(sample)
                teacher.history.clear()
                def show(value):
                    if len(value.split()) >= 5 and "partial" not in row:
                        row.update(partial=value, partial_s=time.perf_counter()-start)
                teacher.on_partial = show
                teacher.on_sentence = lambda value: row.setdefault("sentence_s",time.perf_counter()-start)
                start=time.perf_counter()
                awake=awake_seconds()
                try:
                    row["answer"]=await teacher.ask_text("Give a direct correction in two short English sentences. Use the evidence below.",
                                                         json.dumps(dict(question=question, passages=passages)))
                finally:
                    if awake is not None:
                        row["awake_s"]=awake_seconds()-awake
                    row.update(elapsed=time.perf_counter()-start, metrics=provider.latency.copy(),
                               lease_ram=provider.lease.available_mib)
                row["after"]=await inventory(client)
                row["end_resources"]=await asyncio.to_thread(sample)
            except Exception as exc:
                row["error"]=repr(exc)
            finally:
                if job:
                    if case == "notes" and not job.done():
                        job.cancel()
                    result, = await asyncio.gather(job,return_exceptions=True)
                    row["background"]=repr(result) if isinstance(result, BaseException) else len(result)
                with path.open("a", encoding="utf8") as f:
                    print(json.dumps(row), file=f,flush=True)


if __name__ == "__main__":
    asyncio.run(run(Path(sys.argv[1]),sys.argv[2:]))
