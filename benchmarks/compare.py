"""Run the same local model and local tutor on a reproducible, bounded classroom workload."""

import asyncio
import json
import os
import re
import secrets
import statistics
import tempfile
import time
from pathlib import Path

import httpx

from app import main as api
from app.providers.local import Ollama
from benchmarks.deterministic import cases


async def compare(count):
    token = secrets.token_hex(24)
    os.environ["GUTS_API_ACCOUNTS"] = json.dumps({"benchmark": token})
    baseline = Ollama(api.config.local_model)
    baseline.max_output = 32
    with tempfile.TemporaryDirectory() as folder:
        api.config.data_dir = Path(folder)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api.app),
            base_url="http://test",
            headers={"Authorization": "Bearer " + token},
        ) as client:
            results = {"baseline": [], "tutor": []}
            for question, gold in list(cases())[:count]:
                for name in results:
                    start = time.perf_counter()
                    if name == "tutor":
                        res = await client.post("/api/v1/chat", json={"question": question})
                        res.raise_for_status()
                        answer = res.json()["answer"]
                    else:
                        answer = await baseline.answer(
                            [
                                {
                                    "role": "system",
                                    "content": "Return only the exact final answer. Use x = value for equations.",
                                },
                                {"role": "user", "content": question},
                            ]
                        )
                    elapsed = time.perf_counter() - start
                    clean = lambda s: re.sub(r"[\s`$*.]", "", s).casefold()
                    correct = clean(answer) == clean(gold)
                    results[name].append((elapsed, correct))
                    print(
                        json.dumps(
                            {
                                "route": name,
                                "question": question,
                                "expected": gold,
                                "answer": answer,
                                "latency_s": elapsed,
                                "exact_match": correct,
                            }
                        ),
                        flush=True,
                    )
            for name, values in results.items():
                print(
                    json.dumps(
                        {
                            "route": name,
                            "questions": count,
                            "exact_matches": sum(x[1] for x in values),
                            "median_s": statistics.median(x[0] for x in values),
                        }
                    ),
                    flush=True,
                )


if __name__ == "__main__":
    import sys

    asyncio.run(compare(int(sys.argv[1]) if len(sys.argv) > 1 else 100))
