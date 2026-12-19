"""Real loopback transport with an injected missing tag. No model installation changes."""
import asyncio
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

from app.providers import local
from app.providers.desktop import LocalTeacher
from app.core.trace import trace, notebook_progress
from app.cognition.lesson_plan import prepare_lesson


async def trial(path):
    teacher = LocalTeacher("qwen3:1.7b")
    provider = teacher.provider
    manager = provider.manager
    missing = "guts-edu-absent-test:1"
    with path.open("x",encoding="utf8") as f:
        def log(**values):
            print(json.dumps(values),file=f,flush=True)

        before = await manager.snapshot()
        assert before["installed"] and missing not in before["installed"]
        log(event="before", snapshot=before)
        with patch.dict(local.LOCAL_ALTERNATES,{missing:provider.model}):
            provider.selected_model = missing
            for q in ("In one sentence, what is condensation?", "Give a short example of it."):
                start = time.perf_counter()
                try:
                    answer = await teacher.ask_text("You teach science. Use one sentence.",q)
                    log(event="answer", question=q, answer=answer, seconds=time.perf_counter()-start,
                        metrics=provider.latency, recovery=provider.last_recovery, history=len(teacher.history))
                except RuntimeError as exc:
                    log(event="failure", error=str(exc), health=manager.health)
                    return
        assert provider.last_recovery and provider.selected_model == provider.model and len(teacher.history)==4
        log(event="after", snapshot=await manager.snapshot())
        for topic in ("Python functions and parameters", "Introduction to optics"):
            marks = {}
            start = time.perf_counter()
            token = trace.set((start,marks))
            progress = notebook_progress.set(lambda name, outline: log(event=name, outline=outline,
                                                                      seconds=time.perf_counter()-start))
            previous = provider.latency
            try:
                chapter, text, diagram = await prepare_lesson(teacher, topic, "", "English", depth="detailed")
                fields = dict(chapter=chapter, rendered=text, diagram=bool(diagram))
            except RuntimeError as exc:
                fields = dict(error=str(exc))
            finally:
                trace.reset(token)
                notebook_progress.reset(progress)
            log(event="lesson", topic=topic, seconds=time.perf_counter()-start, marks=marks,
                metrics=provider.latency if provider.latency is not previous else None, **fields)


if __name__ == "__main__":
    asyncio.run(trial(Path(sys.argv[1])))
