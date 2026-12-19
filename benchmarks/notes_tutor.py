"""Run a synthetic classroom request through the installed loopback model."""

import asyncio
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

from app.cognition.classroom_v6 import Session, generate
from app.cognition.live_notes import live_notes
from app.providers.desktop import LocalTeacher


async def main():
    out = Path("docs/test-runs") / sys.argv[1]
    out.mkdir(exist_ok=True)
    plan = Session(
        "Demo",
        "Beginner",
        "Earth science",
        sys.argv[4] if len(sys.argv) > 4 else "Water cycle",
        instructions=sys.argv[2],
        teaching="Hinglish",
    )
    teacher = LocalTeacher(sys.argv[3] if len(sys.argv) > 3 else "qwen3:1.7b")
    original = teacher.provider.answer

    async def record(messages, schema):
        raw = await original(messages, schema)
        (out / ("raw.json" if "title" in schema["properties"] else "continuation.json")).write_text(
            raw, encoding="utf8"
        )
        return raw

    teacher.provider.answer = record

    def progress(stage, value):
        if stage == "Draft":
            (out / "draft.md").write_text(value, encoding="utf8")

    live_notes.set(progress)
    start = time.perf_counter()
    try:
        pages, _ = await generate(plan, teacher, lambda *args: None)
        (out / "pages.json").write_text(
            json.dumps([asdict(p) for p in pages], ensure_ascii=False, indent=2), encoding="utf8"
        )
        print(len(pages), [p.title for p in pages])
    finally:
        metrics = {
            "seconds": time.perf_counter() - start,
            "model": teacher.provider.selected_model,
            "latency": teacher.provider.latency,
        }
        (out / "timing.json").write_text(json.dumps(metrics, default=str))
        print(metrics)


if __name__ == "__main__":
    asyncio.run(main())
