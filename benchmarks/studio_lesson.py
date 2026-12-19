"""Separate processes for save and resume. Isolated store, no real audio."""

import asyncio
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch


def exercise(folder, stage):
    import main
    from ui.classroom_v6 import Classroom

    show = Classroom.show
    ok = []

    def launch(w):
        show(w)
        w.tts.set_muted(True)

        async def run():
            try:
                await asyncio.sleep(0.6)
                if stage == "save":
                    w.name.setText("Student")
                    w.subject.setText("Physics")
                    w.topic.setText("Uniform motion")
                    w.teaching.setCurrentText("English")
                    w.syllabus.setPlainText("Uniform motion")
                    w.grab().save(str(folder / "form.png"))
                    w.create.click()
                    assert w.stack.currentIndex() == 1
                    await asyncio.sleep(0.9)
                    w.grab().save(str(folder / "generation.png"))
                    await w.work
                    assert w.phase == "Review", w.time_label.text()
                    levels = []
                    w.voice_meter.valueChanged.connect(levels.append)
                    w.tts.output.setMuted(True)
                    w.tts.set_muted(False)
                    clip = Path("docs/test-runs/v65-audio/after/0.wav").read_bytes()
                    await w.tts._play("Sample", (clip, "sample.wav"))
                    w.tts.set_muted(True)
                    (folder / "meter.json").write_text(json.dumps(levels))
                    assert len(w.pages) > 1
                    w.review_visual.choice.setCurrentIndex(4)
                    assert "6 m" in w.review_visual.context
                    w.edits.setPlainText("Slope gives speed")
                    await asyncio.sleep(0.25)
                    w.grab().save(str(folder / "notebook.png"))
                    w.begin.click()
                    assert w.phase == "Waiting"
                    w.focus_visual.choice.setCurrentIndex(4)
                    w.query.setText("Explain this")
                    w.submit()
                    assert "6 m" in w.log.toPlainText() and w.index == 0
                    await asyncio.sleep(0.25)
                    w.grab().save(str(folder / "teaching.png"))
                    w.query.setText("No")
                    w.submit()
                    assert w.index == 0 and w.attempts[0] == 1
                    w.query.setText("Yes")
                    w.submit()
                    assert w.index == 1
                    w.toggle()
                    assert w.phase == "Paused"
                    w.toggle()
                    w.end.click()
                    assert (w.folder / "resume.json").exists()
                    w.grab().save(str(folder / "report.png"))
                else:
                    w.resume_last.click()
                    assert w.phase == "Review" and w.index == 1 and w.ack == {0}
                    assert w.edits.toPlainText() == "Slope gives speed"
                    assert w.questions == ["Explain this"] and w.attempts[0] == 1
                    w.begin.click()
                    assert w.phase == "Waiting" and w.index == 1
                    w.move(-1)
                    assert "6 m" in w.focus_visual.context
                    w.resize(980, 720)
                    await asyncio.sleep(0.3)
                    w.grab().save(str(folder / "restored.png"))
                (folder / (stage + ".json")).write_text(
                    json.dumps(
                        {
                            "stage": stage,
                            "count": len(w.pages),
                            "ack": list(w.ack),
                            "questions": w.questions,
                            "choices": w.visual_choices,
                            "seconds": w.preparation,
                        }
                    )
                )
                ok.append(True)
            except Exception:  # noqa: BLE001 - retain failure evidence and close Qt
                import traceback

                traceback.print_exc()
            finally:
                w.close()

        asyncio.get_event_loop().create_task(run())

    with patch.object(Classroom, "show", launch):
        main.main()
    assert ok


if __name__ == "__main__":
    folder = Path("docs/test-runs") / sys.argv[1]
    if len(sys.argv) > 2:
        exercise(folder, sys.argv[2])
    else:
        folder.mkdir(exist_ok=False)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            for stage in ["save", "resume"]:
                subprocess.run(
                    [sys.executable, "-m", "benchmarks.studio_lesson", sys.argv[1], stage],
                    check=True,
                    timeout=180,
                    env=dict(os.environ, GUTS_DATA_DIR=tmp, GUTS_STUDIO="1"),
                )
