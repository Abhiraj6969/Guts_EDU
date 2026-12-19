"""Serial local subject smoke tests. No microphone or cloud requests."""

import asyncio
import json
from pathlib import Path
import sys
import time

from app.cognition.classroom_v6 import Session, generate
from app.providers.desktop import LocalTeacher


async def run(path):
    teacher = LocalTeacher("qwen3:1.7b")
    with path.open("x", encoding="utf8") as out:
        for topic in (
            "Artificial intelligence",
            "Python",
            "Java",
            "Computer networking",
            "Physics",
            "Dendrochronology",
        ):
            row = dict(topic=topic)
            start = time.monotonic()
            try:
                pages, _ = await generate(
                    Session("Sample", "Beginner", topic, topic), teacher, lambda *_: None
                )
                row.update(pages=len(pages), first=vars(pages[0]))
            except Exception as exc:
                row.update(error=str(exc))
            print(json.dumps(dict(**row, seconds=time.monotonic() - start)), file=out, flush=True)


if __name__ == "__main__":
    asyncio.run(run(Path(sys.argv[1])))
