"""Replay an actual recorded local draft, then teach it with live loopback inference."""

import asyncio
import json
import os
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import main
from ui.classroom_v6 import Classroom


def run():
    out = Path("docs/test-runs/notes-desktop")
    out.mkdir(exist_ok=True)
    original = Classroom.show
    done = []

    def show(room):
        original(room)
        room.tts.output.setMuted(True)
        room.tts.set_muted(True)

        async def replay(*args):
            return Path("docs/test-runs/notes-separated/raw.json").read_text(encoding="utf8")

        async def drive():
            try:
                room.name.setText("Student")
                room.subject.setText("Earth science")
                room.topic.setText("Water cycle")
                room.instructions.setPlainText("8 sections with examples")
                room.notes.setCurrentText("English")
                room.teaching.setCurrentText("Hinglish")
                room.level.setText("Beginner")
                room.mode.setCurrentText("Detailed")
                with patch.object(room.engine.ai.provider, "answer", replay):
                    room.create.click()
                    await room.work
                assert len(room.pages) == 8 and room.phase == "Review", room.time_label.text()
                assert all(p.example and p.mistake and p.question and p.narrated for p in room.pages)
                with patch(
                    "ui.classroom_v6.QFileDialog.getSaveFileName", return_value=(str(out / "lesson.html"), "")
                ):
                    room.export()
                for i in [1, 6, 7, 0]:
                    room.contents.setCurrentRow(i)
                    await asyncio.sleep(0.18)
                    room.grab().save(str(out / f"page-{i + 1}.png"))
                start = time.perf_counter()
                room.begin.click()
                if room.work:
                    await room.work
                elapsed = time.perf_counter() - start
                await asyncio.sleep(0.2)
                room.grab().save(str(out / "teaching.png"))
                text = room.log.toPlainText()
                (out / "transcript.txt").write_text(text, encoding="utf8")
                print(room.phase, elapsed)
                from app.voice.synthesis import Synthesizer

                synth = Synthesizer("data/voices")
                from app.education.process_examples import HINDI, WATER
                from app.voice.teaching import mixed_reply

                assert all(mixed_reply(p.speech) for p in room.pages)
                for name, line in [
                    ("english", WATER["condensation"][-1]),
                    ("hinglish", room.pages[0].speech),
                    ("hindi", HINDI[1]),
                ]:
                    (out / f"{name}.wav").write_bytes(await asyncio.to_thread(synth.wav, line))
                (out / "metrics.json").write_text(
                    json.dumps({"phase": room.phase, "translation_time": elapsed, "pages": len(room.pages)})
                )
                assert room.phase == "Waiting"
                done.append(True)
            finally:
                room.close()

        asyncio.get_event_loop().create_task(drive())

    with (
        tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder,
        patch.dict(os.environ, GUTS_DATA_DIR=folder),
        patch.object(Classroom, "show", show),
    ):
        main.main()
    assert done


if __name__ == "__main__":
    run()
