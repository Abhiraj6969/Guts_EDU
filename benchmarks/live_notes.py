"""Probe actual Qt clicks, provider timings and notebook paint during local inference."""

import asyncio
import json
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import main
from ui.classroom_v6 import Classroom
from app.core.trace import trace


def run(folder, topic, baseline=False):
    folder.mkdir(exist_ok=False)
    original = Classroom.show
    passed = []

    def show(w):
        original(w)
        w.tts.set_muted(True)

        async def probe():
            start = time.perf_counter()
            stages = {}
            trace.set((start, stages))

            def event(name, **kw):
                with (folder / "events.jsonl").open("a", encoding="utf8") as file:
                    print(
                        json.dumps(
                            dict(
                                event=name,
                                t=round(time.perf_counter() - start, 3),
                                screen=w.stack.currentIndex(),
                                phase=w.phase,
                                status=w.time_label.text()[:150],
                                book=len(w.book.toPlainText()),
                                **kw,
                            )
                        ),
                        file=file,
                    )

            try:
                w.name.setText("Abhiraj")
                w.level.setText("Class 12")
                w.subject.setText(topic)
                w.topic.setText(topic)
                w.minutes.setValue(60)
                w.mode.setCurrentText("Detailed")
                w.notes.setCurrentText("English")
                w.teaching.setCurrentText("Hinglish")
                w.syllabus.setPlainText(topic)
                w.create.click()
                event("click")
                last = start
                gaps = []
                changes = []
                pinned = None
                old = ""
                while not w.work.done():
                    await asyncio.sleep(0.1)
                    now = time.perf_counter()
                    gaps.append(now - last)
                    last = now
                    if len(gaps) == 4:
                        w.resize(1030, 790)
                        event("resize", width=w.width())
                    content = w.book.toPlainText()
                    bar = w.book.verticalScrollBar()
                    if not baseline and w.phase == "Preparing" and bar.maximum() > 80:
                        if pinned is None:
                            bar.setValue(7)
                            pinned = now
                        elif 0 < pinned < now - 0.6:
                            event("scroll", position=bar.value())
                            assert bar.value() == 7
                            w.latest.click()
                            pinned = -1
                    if content != old:
                        changes.append(len(content))
                        old = content
                        if len(changes) in (1, 5, 15, 40):
                            event("content", text=content[:150])
                        if len(changes) == 15:
                            w.grab().save(str(folder / "stream.png"))
                    if len(gaps) % 50 == 0:
                        event("heartbeat", stages=stages)
                    if baseline and "token" in stages and now - start > stages["token"]["s"] + 4:
                        event("baseline", stages=stages, max_gap=max(gaps))
                        w.create.click()
                        await asyncio.gather(w.work, return_exceptions=True)
                        passed.append(True)
                        return
                event(
                    "done",
                    stages=stages,
                    changes=len(changes),
                    max_gap=max(gaps, default=0),
                    message=w.time_label.text(),
                )
                assert w.phase == "Review" and w.begin.isEnabled()
                w.grab().save(str(folder / "checked.png"))
                w.begin.click()
                async with asyncio.timeout(50):
                    while w.phase != "Waiting":
                        await asyncio.sleep(0.1)
                assert w.index == 0 and not w.ack
                w.query.setText("yes maybe")
                w.submit()
                assert w.index == 0
                w.pause.click()
                w.pause.click()
                assert w.index == 0
                w.finish()
                event("finish")
                passed.append(True)
            except Exception:
                event("failure", error=traceback.format_exc())
            finally:
                w.close()

        asyncio.get_event_loop().create_task(probe())

    with (
        tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp,
        patch.dict(os.environ, GUTS_DATA_DIR=tmp),
        patch.object(Classroom, "show", show),
    ):
        main.main()
    assert passed


if __name__ == "__main__":
    run(Path(sys.argv[1]), sys.argv[2], "--before" in sys.argv)
