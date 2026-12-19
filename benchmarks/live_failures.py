"""Isolated failure injection through real classroom controls. No hardware or cloud."""

import asyncio
import json
import os
import tempfile
import traceback
from pathlib import Path
from unittest.mock import patch
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import main
from ui.classroom_v6 import Classroom
from app.cognition.live_notes import notify, live_notes
from app.cognition.notebook import python_starter


def run(output):
    success = []
    original = Classroom.show

    def show(w):
        original(w)
        w.tts.set_muted(True)

        def record(event, **data):
            with output.open("a", encoding="utf8") as f:
                print(
                    json.dumps(
                        dict(
                            event=event,
                            state=w.generation_state,
                            sections=len(w.completed),
                            status=w.time_label.text(),
                            **data,
                        )
                    ),
                    file=f,
                )

        async def exercise():
            try:
                w.subject.setText("Mathematics")
                w.topic.setText("Differentiation")
                w.syllabus.setPlainText("Limits\nIndependent example")
                w.create.click()
                first = w.work
                w.create.click()
                assert w.work is first and w.stack.currentIndex() == 1
                async with asyncio.timeout(10):
                    await started.wait()
                record("delayed provider")
                assert w.contents.count() == 1 and not w.begin.isEnabled()
                w.resize(970, 690)
                w.contents.setCurrentRow(0)
                previous = w.book.toPlainText()
                callback[0]("Draft", "test")
                assert w.book.toPlainText() == previous
                w.latest.click()
                callback[0]("Draft", "\n\n".join(["sample paragraph"] * 100))
                bar = w.book.verticalScrollBar()
                assert bar.maximum() > 10
                bar.setValue(4)
                callback[0]("Draft", "\n\n".join(["sample paragraph"] * 110))
                assert bar.value() == 4
                record("scroll retained", position=bar.value())
                w.stop.click()
                await asyncio.gather(first, return_exceptions=True)
                assert released.is_set() and w.generation_state == "CANCELLED"
                record("cancelled and worker released")
                for fault in ("unavailable", "timeout", "invalid"):
                    mode[0] = fault
                    w.retry.click()
                    await w.work
                    assert w.generation_state == "FAILED" and len(w.pages) == 1 and not w.begin.isEnabled()
                    record(fault)
                mode[0] = "valid"
                with patch("app.cognition.lesson_plan.chapter_diagram", side_effect=RuntimeError("diagram")):
                    w.retry.click()
                    await w.work
                assert w.generation_state == "READY" and len(w.pages) == 5
                record("retry with optional diagram unavailable")
                checked = w.book.toPlainText()
                callback[0]("Draft", "stale")
                assert checked == w.book.toPlainText()
                w.begin.click()
                with patch.object(w.mic, "start", return_value=False):
                    w.capture()
                assert not w.recording
                w.tts.on_failure("Speaker unavailable")
                assert w.index == 0 and not w.ack
                record("audio failure, manual controls")
                w.finish()
                w.dashboard()
                w.syllabus.setPlainText("Independent example")
                mode[0] = "slow"
                started.clear()
                released.clear()
                w.create.click()
                await asyncio.wait_for(started.wait(), 5)
                w.close()
                await asyncio.gather(w.work, return_exceptions=True)
                assert released.is_set()
                record("shutdown cancellation")
                success.append(True)
            except Exception:
                traceback.print_exc()
            finally:
                w.close()

        mode = ["slow"]
        started, released = asyncio.Event(), asyncio.Event()
        callback = []

        async def fake(*args):
            if mode[0] == "slow":
                callback.append(live_notes.get())
                started.set()
                try:
                    await asyncio.sleep(60)
                finally:
                    released.set()
            if mode[0] == "unavailable":
                raise RuntimeError("Local model unavailable")
            if mode[0] == "timeout":
                raise TimeoutError
            if mode[0] == "invalid":
                return {"title": "", "notes": []}
            return python_starter()

        w.engine.ai.chapter_notes = fake
        asyncio.get_event_loop().create_task(exercise())

    with (
        tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory,
        patch.dict(os.environ, GUTS_DATA_DIR=directory),
        patch.object(Classroom, "show", show),
    ):
        main.main()
    assert success


if __name__ == "__main__":
    run(Path(sys.argv[1]))
