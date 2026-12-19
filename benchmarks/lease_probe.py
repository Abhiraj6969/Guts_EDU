"""Alternate baseline and short leases over three consecutive desktop turns per block."""

import argparse
import asyncio
import ctypes
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
import psutil

from app.providers.desktop import LocalTeacher
from app.providers.runtime import BASE
from benchmarks.residency import inventory, prepare


def awake_seconds():
    """Windows interrupt time excludes time spent asleep or hibernating."""
    if sys.platform != "win32":
        return None
    ticks = ctypes.c_ulonglong()
    if ctypes.windll.kernel32.QueryUnbiasedInterruptTime(ctypes.byref(ticks)):
        return ticks.value / 10_000_000
    return None


async def run(path, pairs):
    async with httpx.AsyncClient(base_url=BASE, trust_env=False, timeout=60) as client:
        with path.open("x", encoding="utf-8") as out:
            for pair in range(pairs):
                for grace in ((0, 20) if pair % 2 == 0 else (20, 0)):
                    teacher = LocalTeacher("qwen3:1.7b")
                    teacher.provider.lease.grace_seconds = grace
                    try:
                        await prepare(client, teacher, False)
                    except (RuntimeError, httpx.HTTPError) as error:
                        out.write(json.dumps(dict(pair=pair, grace=grace, phase="preparation",
                                                  error=str(error), utc=datetime.now(timezone.utc).isoformat())) + "\n")
                        raise
                    for topic in ("gravity", "sound", "ice"):
                        teacher.history.clear()
                        row = dict(pair=pair, grace=grace, topic=topic, before=await inventory(client),
                                   ram_mib=psutil.virtual_memory().available // 2**20,
                                   utc=datetime.now(timezone.utc).isoformat())
                        started = time.perf_counter()
                        awake = awake_seconds()
                        def visible(partial):
                            if any(c.isalnum() for c in partial):
                                row.setdefault("visible_s", time.perf_counter() - started)
                        teacher.on_partial = visible
                        try:
                            row["answer"] = await teacher.ask_text("Give one short English sentence.", "Explain " + topic + ".")
                            row.update(teacher.provider.latency)
                        except RuntimeError as exc:
                            row.update(error=str(exc), cause=type(exc.__cause__).__name__)
                        row["elapsed_s"] = time.perf_counter() - started
                        end_awake = awake_seconds()
                        if awake is not None and end_awake is not None:
                            row["awake_s"] = end_awake - awake
                            row["clock_gap_s"] = row["elapsed_s"] - row["awake_s"]
                        row["lease_seconds"] = max(0, teacher.provider.lease.lease_until - (teacher.provider.lease.last_success or 0))
                        row["after"] = await inventory(client)
                        row["end_utc"] = datetime.now(timezone.utc).isoformat()
                        out.write(json.dumps(row) + "\n")
                        out.flush()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--pairs", type=int, choices=range(1, 11), default=3)
    args = parser.parse_args()
    asyncio.run(run(args.path, args.pairs))
