"""Production desktop test, synthetic student and isolated lesson storage."""

import asyncio
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import main
from ui.classroom_v6 import Classroom


def run(out):
    out.mkdir(exist_ok=True)
    original = Classroom.show
    done = []

    def show(w):
        original(w)
        w.tts.output.setMuted(True)
        w.tts.set_muted(True)

        def submit(text):
            w.query.setText(text)
            w.submit()

        async def drive():
            try:
                w.name.setText("Student")
                w.subject.setText("Machine Learning")
                w.topic.setText("Introduction to Machine Learning")
                w.notes.setCurrentText("English")
                w.teaching.setCurrentText("Hinglish")
                w.level.setText("Beginner")
                w.mode.setCurrentText("Detailed")
                start = time.perf_counter()
                w.create.click()
                assert w.stack.currentIndex() == 1
                await w.work
                assert len(w.pages) == 5 and w.phase == "Review", w.time_label.text()
                elapsed = time.perf_counter() - start
                with patch(
                    "ui.classroom_v6.QFileDialog.getSaveFileName", return_value=(str(out / "lesson.html"), "")
                ):
                    w.export()
                for i in range(5):
                    w.contents.setCurrentRow(i)
                    await asyncio.sleep(0.12)
                    w.grab().save(str(out / f"notes-{i + 1}.png"))
                w.contents.setCurrentRow(0)
                # Use the approved local voices without using the student's storage.
                w.tts.synthesizer.directory = Path("data/voices")
                actual = w.tts.synthesizer.wav
                voices = []

                def render(text, **options):
                    audio = actual(text, **options)
                    voices.append([options.get("delivery"), len(audio or b"")])
                    return audio

                w.tts.synthesizer.wav = render
                w.tts.set_muted(False)
                assert w.tts.output.isMuted()
                start = time.perf_counter()
                w.begin.click()
                async with asyncio.timeout(25):
                    while not w.tts.player.isPlaying():
                        await asyncio.sleep(0.03)
                latency = time.perf_counter() - start
                await asyncio.sleep(0.3)
                w.toggle()
                assert not w.tts.player.isPlaying() and w.phase == "Paused"
                w.tts.set_muted(True)
                w.toggle()
                assert w.phase == "Waiting"
                pauses = []
                for i, answers in enumerate(
                    [
                        ("rules", "training data"),
                        ("calculator", "supervised learning"),
                        ("marks", "study hours"),
                        ("60", "80"),
                        ("predict", "fit()"),
                    ]
                ):
                    assert w.index == i and w.phase == "Waiting"
                    for action in ("pause", "break", "repeat", "language"):
                        if action == "pause":
                            w.toggle()
                            w.toggle()
                        elif action == "break":
                            w.take_break()
                            w.toggle()
                        elif action == "repeat":
                            submit("explain again")
                            submit("resume")
                        else:
                            submit("explain in Hindi")
                            submit("explain in Hinglish")
                        assert w.index == i and w.phase == "Waiting" and i not in w.ack
                        pauses.append([i, action, w.phase])
                    if i == 3:
                        for h in range(9):
                            w.ml_slide.slider.setValue(h)
                            assert f"{10 * h + 20} marks" in w.ml_slide.label.text()
                        w.ml_slide.slider.setValue(6)
                        submit("explain this graph")
                    if i == 4:
                        submit("show code")
                    for answer, k in zip(answers, ("incorrect", "correct"), strict=True):
                        if i == 0:
                            w.tts.set_muted(False)
                            assert w.tts.output.isMuted()
                        submit(answer)
                        if i == 0:
                            async with asyncio.timeout(20):
                                while not w.tts.player.isPlaying():
                                    await asyncio.sleep(0.03)
                            assert (
                                voices[-1][0] == ("patient" if k == "incorrect" else "bright")
                                and voices[-1][1] > 44
                            )
                            w.tts.set_muted(True)
                        assert w.ml_scores[-1]["result"] == k and w.index == i and i not in w.ack
                    await asyncio.sleep(0.15)
                    w.grab().save(str(out / f"teach-{i + 1}.png"))
                    submit("yes")
                assert w.phase == "Finished" and len(w.ack) == 5
                (out / "deliveries.json").write_text(json.dumps(voices))
                await asyncio.sleep(0.15)
                w.grab().save(str(out / "report.png"))
                (out / "results.json").write_text(
                    json.dumps(
                        {
                            "ready": elapsed,
                            "first_player_start": latency,
                            "paused_during_playback": True,
                            "controls": pauses,
                            "answers": w.ml_scores,
                            "ack": sorted(w.ack),
                        },
                        indent=2,
                    )
                )
                (out / "transcript.txt").write_text(w.log.toPlainText(), encoding="utf8")
                done.append(True)
            except Exception:  # noqa: BLE001
                import traceback

                traceback.print_exc()
            finally:
                w.close()

        asyncio.get_event_loop().create_task(drive())

    with (
        tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp,
        patch.dict(os.environ, GUTS_DATA_DIR=tmp),
        patch.object(Classroom, "show", show),
    ):
        main.main()
    assert done


if __name__ == "__main__":
    run(Path(sys.argv[1]))
