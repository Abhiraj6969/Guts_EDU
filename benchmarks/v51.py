"""Local percentile measurements. Uses a temporary account and synthetic questions."""

import asyncio
import io
import json
import math
import statistics
import tempfile
import time
from contextlib import redirect_stdout
from pathlib import Path

from app import main as api
from app.providers.desktop import LocalTeacher
from app.retrieval.desktop import DesktopRetrieval
from benchmarks.interrupt import measure
from core.ai_manager import AIManager
from core.config import AppConfig
from education.adaptive_learning import AdaptiveLearningEngine
from focus.session_reporter import SessionReporter
from focus.timer import StudyTimer
from storage.database import Database
from storage.learning_profile import LearningProfileStore
from storage.memory import CompactMemoryBrain
from storage.passage_search import PassageSearch


def summary(values):
    return {
        "n": len(values),
        "median_ms": round(statistics.median(values), 2),
        "p95_ms": round(sorted(values)[math.ceil(0.95 * len(values)) - 1], 2),
    }


async def run():
    with tempfile.TemporaryDirectory() as root:
        config = AppConfig(data_dir=Path(root))
        api.config.data_dir = config.data_dir
        store = LearningProfileStore(Database(config.db_path))
        reporter = SessionReporter(config, store)
        profile = store.get_profile()
        ready = asyncio.Event()

        async def report_work():
            ready.set()
            for _ in range(12):
                session = await asyncio.to_thread(store.create_session, 20)
                await asyncio.to_thread(
                    reporter.finish, profile, session, StudyTimer(20), ["Waves"], 0, False
                )
                await asyncio.sleep(0.01)

        background = asyncio.create_task(report_work())
        await ready.wait()
        cached = []
        for _ in range(40):
            start = time.perf_counter()
            reply = await api.chat(api.Question(question="Good morning, GUTS!"), "benchmark")
            assert reply["answer"] == "Good morning!"
            cached.append((time.perf_counter() - start) * 1000)
            await asyncio.sleep(0)
        await background
        print(json.dumps({"greeting_with_report_work": summary(cached)}), flush=True)
        interrupt = []
        for _ in range(7):
            output = io.StringIO()
            with redirect_stdout(output):
                await measure()
            interrupt.append(json.loads(output.getvalue())["interrupt_callback_ms"])
        print(json.dumps({"interrupt": summary(interrupt)}), flush=True)
        teacher = LocalTeacher(config.local_model)
        first = []
        for topic in ("gravity", "ice", "sound", "rain", "mirrors"):
            times = []
            start = time.perf_counter()
            teacher.on_partial = lambda segment: (
                times.append(time.perf_counter()) if segment.strip() and not times else None
            )
            await teacher.ask_text("Give one short English sentence.", f"Explain {topic}.")
            first.append((times[0] - start) * 1000)
        print(json.dumps({"normal_first_text": summary(first), "samples_ms": first}), flush=True)

        search = PassageSearch(store.db)
        teacher = LocalTeacher(config.local_model)
        manager = AIManager(
            config,
            teacher,
            search,
            AdaptiveLearningEngine(store),
            CompactMemoryBrain(store.db),
            retrieval=DesktopRetrieval(search, teacher.provider.slot),
        )
        foreground = []
        for question in (
            "How are you today?",
            "Tell me a joke about rain",
            "What is your name?",
            "Let's chat about music",
            "How are you feeling?",
        ):
            arrived = []
            teacher.on_partial = lambda segment: (
                arrived.append(time.perf_counter()) if segment.strip() and not arrived else None
            )
            start = time.perf_counter()
            await manager.text(profile, question, "")
            foreground.append((arrived[0] - start) * 1000)
        print(json.dumps({"desktop_casual_text_warm": summary(foreground)}), flush=True)


if __name__ == "__main__":
    asyncio.run(run())
