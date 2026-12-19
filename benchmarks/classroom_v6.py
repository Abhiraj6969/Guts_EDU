"""Exercise production desktop in an isolated data folder with real Piper and a silent sink."""

import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import traceback
from unittest.mock import patch

from core.config import get_data_dir


def run(output):
    voices = get_data_dir() / "voices"
    output.mkdir(exist_ok=False)
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    import main
    from ui.classroom_v6 import Classroom

    original = Classroom.show
    done = []

    def launch(w):
        original(w)
        t = time.monotonic()

        def record(event, **values):
            with (output / "events.jsonl").open("a", encoding="utf8") as log:
                print(
                    json.dumps(dict(event=event, seconds=round(time.monotonic() - t, 3), **values)), file=log
                )

        async def play(text, prepared):
            record("prepared", text=text, size=len(prepared[0]) if prepared else 0)
            return bool(prepared)

        w.tts.synthesizer.directory = voices
        w.tts._play = play

        async def idle():
            async with asyncio.timeout(60):
                while w.tts.speaking or w.phase == "Answering":
                    await asyncio.sleep(0.05)

        async def exercise():
            try:
                await asyncio.sleep(0.1)
                assert not w.recording and w.stack.currentIndex() == 0
                record("setup")
                w.grab().save(str(output / "setup.png"))
                w.name.setText("Abhiraj")
                w.level.setText("Class 12")
                w.subject.setText("Mathematics")
                w.teaching.setCurrentText("Hinglish")
                from app.cognition.classroom_v6 import ambiguous

                for phrase in ("Derivation", "Differentiation", "Derivatives"):
                    clip = await asyncio.to_thread(w.tts.synthesizer.wav, phrase)
                    (output / (phrase + ".wav")).write_bytes(clip)
                    before = time.monotonic()
                    with (
                        patch.object(w.mic, "start", return_value=True),
                        patch.object(w.mic, "finish_manual_phrase", return_value=clip),
                    ):
                        w.capture()
                        w.release()
                        await w.work
                    record(
                        "speech",
                        reference=phrase,
                        raw=w.transcripts[-1],
                        field=w.topic.text(),
                        typed_ambiguous=ambiguous(phrase),
                        heard_ambiguous=ambiguous(w.topic.text()),
                        latency=time.monotonic() - before,
                    )
                    assert w.phase == "Setup" and not w.pages
                w.topic.setText("Derivation")
                w.create.click()
                assert "calculus" in w.status.text() and not w.pages
                w.topic.setText("Differentiation")
                w.syllabus.setPlainText(
                    "Limits\nDerivatives\nDifferentiation from first principles\nStandard differentiation formulas\nProduct rule\nQuotient rule\nChain rule\nSolved numericals\nApplications"
                )
                w.create.click()
                await w.work
                record("notebook", phase=w.phase, count=len(w.pages), status=w.status.text())
                assert w.phase == "Review" and len(w.pages) == 9 and not w.seen
                w.edits.setPlainText("Review the chain rule.")
                assert w.path.read_text() == "Review the chain rule."
                w.contents.setCurrentRow(1)
                w.grab().save(str(output / "notebook.png"))
                assert w.plot.isVisible()
                await idle()
                assert not w.seen
                w.begin.click()
                await idle()
                assert w.phase == "Waiting" and w.index == 0 and not w.ack
                w.query.setText("No")
                w.submit()
                await idle()
                assert w.pages[0].alternate in w.log.toPlainText() and w.index == 0
                w.query.setText("Why can't I divide by zero in a limit?")
                w.submit()
                await idle()
                record("dialogue", log=w.log.toPlainText(), error=w.raw.text())
                assert "unique answer nahi" in w.log.toPlainText()
                assert w.index == 0 and not w.ack and not w.raw.text()
                w.query.setText("Yes")
                w.submit()
                assert w.index == 1
                w.pause.click()
                assert w.phase == "Paused" and not w.tts.speaking
                await asyncio.sleep(0.15)
                w.pause.click()
                await idle()
                assert w.index == 1 and w.ack == {0}
                w.grab().save(str(output / "slides.png"))
                w.take_break()
                assert w.phase == "Break"
                await asyncio.sleep(0.1)
                w.toggle()
                assert w.break_seconds > 0 and w.index == 1
                w.mute()
                w.finish()
                report = json.loads(next(w.folder.glob("session-*.json")).read_text(encoding="utf8"))
                assert report["acknowledged"] == ["Limits"] and len(report["questions"]) == 1
                record("report", report=report)
                w.stack.setCurrentIndex(0)
                w.load()
                w.create.click()
                await w.work
                assert w.edits.toPlainText() == "Review the chain rule."
                w.begin.click()
                w.elapsed = w.limit
                w.tick()
                assert w.phase == "Expired" and w.index == 0
                w.extend()
                assert w.limit == 4500 and w.index == 0
                record("simulated expiry and extension", limit=w.limit)
                done.append(True)
            except Exception:
                record("failure", trace=traceback.format_exc())
                traceback.print_exc()
            finally:
                w.close()

        asyncio.get_event_loop().create_task(exercise())

    with (
        tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder,
        patch.dict(os.environ, GUTS_DATA_DIR=folder),
        patch.object(Classroom, "show", launch),
    ):
        main.main()
    assert done


if __name__ == "__main__":
    run(Path(sys.argv[1]))
