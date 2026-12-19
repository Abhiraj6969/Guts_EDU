"""Run python -m benchmarks.paper_preview for a local classroom walkthrough."""
import asyncio
import os
import tempfile
from pathlib import Path
from unittest.mock import patch
import main
from ui.classroom_v6 import Classroom, live_notes
from app.education.ml_course import pages

async def sample(plan, ai, progress, completed):
    deck = pages(plan)
    emit = live_notes.get()
    emit("Plan", ([p.title for p in deck], []))
    for p in deck:
        progress(p.title, [p])
        emit("Section", (p.title, [p]))
    return deck, []

def run():
    output = Path("docs/test-runs/paper")
    full_slide = os.getenv("GUTS_TEST_FULL_SLIDE") == "1"
    if full_slide:
        output = Path("docs/test-runs/full-slide")
    if os.getenv("GUTS_STUDIO")=="1":
        output /= "studio"
    output.mkdir(exist_ok=True, parents=True)
    show = Classroom.show
    errors = []

    async def drive(w):
        async def shot(name):
            await asyncio.sleep(.35)
            print(name, w.width(), w.height(), w.phase, flush=True)
            assert w.grab().save(str(output / (name + ".png")))
        try:
            assert w.folder.resolve().is_relative_to(Path(folder).resolve())
            w.tts.speak = lambda *args, **kwargs: None
            w.engine.ai.provider = None
            w.name.setText("Aarav")
            w.level.setText("Class 12")
            w.subject.setText("Machine Learning")
            w.topic.setText("Introduction to ML")
            w.teaching.setCurrentText("Hinglish")
            w.focus_opt.setChecked(False)
            w.resize(1180,850)
            await shot("setup")
            assert not w.banner.art.isNull()
            w.motion.click()
            assert not w.banner.enabled and not w.banner.motion.state().value
            w.resize(800,680)
            await shot("compact")
            assert w.width() == 800 and w.create.isVisible()
            w.motion.click()
            w.resize(1024,720)
            await shot("laptop")
            assert w.width()==1024 and w.create.isVisible()
            w.resize(1180,850)
            w.create.click()
            await asyncio.sleep(.6)
            assert w.phase == "Review", (w.phase,w.time_label.text(),w.status.text())
            w.contents.setCurrentRow(2)
            await shot("notes")
            transcript = []
            if full_slide:
                def speak(text, on_done=None, **kwargs):
                    transcript.append(text)
                    if on_done:
                        asyncio.get_running_loop().call_soon(on_done)
                w.tts.speak = speak
                w.tts.set_muted(True)
            w.begin.click()
            await shot("lesson")
            assert w.last_stage == 2 and w.log.toPlainText()
            assert w.started is not None
            if full_slide:
                for i, page in enumerate(w.pages):
                    async with asyncio.timeout(10):
                        while w.phase != "Waiting":
                            await asyncio.sleep(.025)
                    assert w.walkthrough.complete and w.index == i
                    assert "doubt" in transcript[-1]
                    assert w.walkthrough.cursor == len(w.walkthrough.parts)*2
                    print("Slide",i+1,len(w.walkthrough.parts),"sections",len(transcript),"utterances")
                    (output / f"slide-{i+1}.txt").write_text("\n\n".join(transcript), encoding="utf8")
                    transcript.clear()
                    if i < len(w.pages)-1:
                        w.accept()
            w.finish()
            await shot("report")
            assert w.stack.currentIndex()==2 and w.last_stage==3
            assert w.metrics[2].text()=="Not taken"
            from ui.study_tools import refresh_report
            w.review_results = [{"correct": True,"topic":"A"},{"correct":False,"topic":"B"}]
            refresh_report(w)
            assert w.metrics[2].text()=="1 / 2"
            print("PASS - layout, motion toggle, lesson, score refresh")
        except Exception as exc:
            errors.append(exc)
        finally:
            w.stack.setCurrentIndex(0)
            w.close()

    def opened(w):
        show(w)
        asyncio.get_event_loop().create_task(drive(w))

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder, patch.dict(
        os.environ, GUTS_DATA_DIR=folder, QT_QPA_PLATFORM="offscreen"
    ), patch.object(Classroom,"show",opened), patch("ui.classroom_v6.generate",sample), patch(
        "ui.classroom_v6.study_tools.send_parent_alert",return_value="Preview only"
    ):
        main.main()
    if errors:
        raise errors[0]

if __name__ == "__main__":
    run()
