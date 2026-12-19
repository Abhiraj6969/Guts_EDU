"""Exercise desktop upload, notebook preparation, and paced playback."""
import asyncio
import os
from unittest.mock import AsyncMock, Mock

import fitz
from PySide6.QtWidgets import QApplication
from core.config import AppConfig
from core.orchestrator import GutsOrchestrator
from ui import dashboard


def test_pdf_notebook_then_continuous_teaching(tmp_path, monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(dashboard, "HAS_WEBENGINE", False)
    path = tmp_path / "waves.pdf"
    with fitz.open() as pdf:
        pdf.new_page().insert_text((50, 60), "Waves transfer energy.")
        pdf.save(path)
    engine = GutsOrchestrator(AppConfig(data_dir=tmp_path))
    notes = [{"line": f"Note {i}.", "explanation": f"Example {i}.", "check": f"Recall {i}?"} for i in range(6)]
    engine.ai.chapter_notes = AsyncMock(return_value={"title": "Waves", "notes": notes,
                                                      "flow": [], "clarification": ""})
    engine.tts.speak = Mock()
    async def check():
        await engine._import_material("Waves", str(path), "pdf", engine.import_id)
        assert "Example 5." in engine.dashboard.notes_view.toPlainText(), engine.dashboard.chat_log.toPlainText()
        assert "Waves transfer energy" in engine.ai.chapter_notes.call_args.args[1]
        assert engine.tutor.lesson_material_id == engine.store.list_materials()[0]["id"]
        engine.tts.speak.assert_not_called()
        assert engine.dashboard.teaching_btn.isEnabled()
        engine._on_speaker_toggled(False)
        engine.dashboard.teaching_btn.click()
        await asyncio.sleep(.01)
        assert not engine.teaching and not engine.line_tutor.state.narrated_lines
        engine.tts.speak.assert_not_called()
        engine._on_speaker_toggled(True)
        engine.dashboard.teaching_btn.click()
        await asyncio.sleep(.01)
        interrupted = engine.tts.speak.call_args.kwargs["on_done"]
        engine._on_speaker_toggled(False)
        interrupted()
        assert not engine.teaching and not engine.line_tutor.state.narrated_lines
        engine._on_speaker_toggled(True)
        engine.dashboard.teaching_btn.click()
        for i in range(4):
            await asyncio.sleep(.01)
            assert engine.tts.speak.call_args_list[-2].args == (f"Note {i}.",)
            assert engine.tts.speak.call_args.args == (f"Example {i}.",)
            engine.tts.speak.call_args.kwargs["on_done"]()
        assert engine.review_prompt == "Recall 1?"
        assert not engine.teaching
        engine.ai.ask_text = AsyncMock(return_value="Correct.")
        engine._on_user_message("Energy")
        async with asyncio.timeout(4):
            while engine.tts.speak.call_args.args != ("Correct.",):
                await asyncio.sleep(.01)
        engine.tts.speak.call_args.kwargs["on_done"]()
        await asyncio.sleep(.01)
        assert engine.tts.speak.call_args.args == ("Example 4.",)
        engine.dashboard.teaching_btn.click()
        assert not engine.teaching
        assert engine._lesson_control("Hey Jarvis, repeat that!")
        await asyncio.sleep(.01)
        assert engine.review_priority == {4: 1}
        assert engine._lesson_control("resume teaching")
        await asyncio.sleep(.01)
        engine.tts.speak.call_args.kwargs["on_done"]()
        await asyncio.sleep(.01)
        engine.tts.speak.call_args.kwargs["on_done"]()
        assert engine.review_prompt == "Recall 4?"
        engine._on_user_message("find in my notes energy")
        async with asyncio.timeout(4):
            while engine.dashboard.board_tabs.currentWidget() != engine.dashboard.source_view:
                await asyncio.sleep(.01)
        assert "page 1" in engine.dashboard.source_view.toPlainText()
        assert engine.review_prompt == "Recall 4?"
        path.write_bytes(b"not a PDF")
        await engine._import_material("Broken", str(path), "pdf", engine.import_id)
        assert "Could not prepare" in engine.dashboard.chat_log.toPlainText()
    asyncio.run(check())
    engine.tts.shutdown()
