"""Synthetic desktop replay with isolated data and controlled foreground titles."""

import asyncio
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QComboBox, QPlainTextEdit, QPushButton

import main
from focus.timer import study_seconds
from ui import study_tools
from ui.classroom_v6 import Classroom


def run():
    out = Path("docs/test-runs/study-studio" if os.getenv("GUTS_STUDIO")=="1" else "docs/test-runs/study-tools")
    out.mkdir(exist_ok=True)
    completed = []
    original = Classroom.show

    def show(room):
        original(room)
        room.tts.set_muted(True)

        async def drive():
            try:
                room.name.setText("Test learner")
                room.level.setText("Beginner")
                room.institution.setText("Demo School")
                room.subject.setText("Science")
                room.topic.setText("Machine learning")
                room.teaching.setCurrentText("English")
                room.notes.setCurrentText("English")
                room.delivery_speed.setCurrentText("Slower")
                room.focus_opt.setChecked(True)
                await asyncio.sleep(0.25)
                room.grab().save(str(out / "profile.png"))
                room.create.click()
                await room.work
                assert room.phase == "Review" and len(room.pages) == 5
                assert room.engine.store.get_profile().institution == "Demo School"
                assert room.tts.synthesizer.rate < room.base_pace
                room.focus_guard._active_title_provider = lambda: "Netflix"
                room.focus_due = study_seconds() + 100
                room.begin.click()
                for j in range(3):
                    study_tools.check_focus(room, study_seconds() + 110 + j * 10)
                assert room.phase == "Paused" and room.focus_cover.isVisible()
                room.grab().save(str(out / "pause.png"))
                room.focus_guard._active_title_provider = lambda: "GUTS EDU"
                room.toggle()
                assert room.phase == "Waiting" and not room.focus_cover.isVisible()
                room.finish()

                def quiz():
                    d = QApplication.activeModalWidget()
                    try:
                        action = d.findChild(QPushButton)
                        options = d.findChild(QComboBox)
                        text = d.findChild(QPlainTextEdit)
                        action.click()
                        for i in range(5):
                            q = text.toPlainText()
                            page = next(p for p in room.pages if p.title == q.splitlines()[0])
                            correct = next(
                                n for n in range(1, options.count()) if f"{n}. " + page.definition in q
                            )
                            if i == 0:
                                d.grab().save(str(out / "quiz.png"))
                            options.setCurrentIndex(correct if i else (correct % 4) + 1)
                            action.click()
                            action.click()
                    finally:
                        d.close()

                QTimer.singleShot(150, quiz)
                room.report_quiz.click()
                assert len(room.review_results) == 5 and sum(a["correct"] for a in room.review_results) == 4
                assert len(study_tools.history(room)) == 5
                saved = json.loads(room.session_file.read_text(encoding="utf8"))
                assert saved["revision_answers"] == room.review_results

                def guardian():
                    d = QApplication.activeModalWidget()
                    d.grab().save(str(out / "guardian.png"))
                    d.findChild(QPushButton).click()

                with patch(
                    "ui.study_tools.QFileDialog.getSaveFileName", return_value=(str(out / "guardian.txt"), "")
                ):
                    QTimer.singleShot(120, guardian)
                    room.guardian_preview.click()
                body = (out / "guardian.txt").read_text(encoding="utf8")
                with patch("ui.study_tools.QFileDialog.getSaveFileName",return_value=(str(out/"guardian.eml"),"")):
                    QTimer.singleShot(120,guardian)
                    room.guardian_preview.click()
                from email import policy
                from email.parser import BytesParser
                message=BytesParser(policy=policy.default).parsebytes((out/"guardian.eml").read_bytes())
                assert not message["To"] and message["X-Unsent"]=="1"
                assert message.get_content().strip()==body.strip()
                assert "4 of 5 correct" in room.summary.toPlainText()
                assert "4 of 5" in body and "Test learner" not in body and "Demo School" not in body
                assert not room.ack
                room.grab().save(str(out / "report.png"))
                (out / "results.json").write_text(
                    json.dumps(saved, ensure_ascii=False, indent=2), encoding="utf8"
                )
                completed.append(True)
            except Exception:  # noqa: BLE001 - propagate failures after closing the window
                import traceback

                traceback.print_exc()
            finally:
                room.close()

        asyncio.get_event_loop().create_task(drive())

    with (
        tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder,
        patch.dict(os.environ, GUTS_DATA_DIR=folder),
        patch.object(Classroom, "show", show),
    ):
        main.main()
    assert completed


if __name__ == "__main__":
    run()
