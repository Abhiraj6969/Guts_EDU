"""Exercise main.main in isolation, with real Qt widgets and no physical devices."""
import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import main
from ui import dashboard


def run(log):
    dashboard.HAS_WEBENGINE = False
    original = main.GutsOrchestrator.start
    results = []
    start = time.monotonic()

    def record(event, **fields):
        results.append(dict(event=event, elapsed=time.monotonic()-start, **fields))
        log.write_text(json.dumps(results, indent=2), encoding="utf8")

    def start_app(engine, loop):
        engine.session_finished.connect(lambda: record("closed"))
        engine.player.start = lambda: None
        engine.tts.set_muted(True)
        engine.permissions.set_microphone(False)
        engine.profile.parent_accountability = False
        original(engine, loop)

        async def exercise():
            try:
                assert engine.onboarding.isVisible()
                record("onboarding")
                engine.onboarding.reject()
                engine._guard_timer.stop()
                assert engine.dashboard.isVisible()
                assert not engine.permissions.state.microphone
                engine._select_voice_mode("auto")
                assert engine.engine.live is None
                box = engine.dashboard.msg_input
                box.setText("Teach me artificial intelligence in Hinglish")
                box.returnPressed.emit()
                async with asyncio.timeout(20):
                    while not engine.dashboard.teaching_btn.isEnabled() or not engine.chapter:
                        await asyncio.sleep(.05)
                notes = engine.dashboard.notes_view.toPlainText()
                assert "80%" in notes and engine.chapter["spec_language"] == "Hinglish"
                record("lesson", characters=len(notes), language=engine.chapter["spec_language"])
                chat = []
                engine.dashboard.chat_added.connect(lambda role, message: chat.append((role,message)))
                for request, expected in (
                        ("Could you show me notebook section 04?", "80%"),
                        ("Please show me the diagram", "Lesson flow"),
                        ("Make a local study report", "Assessment responses"),
                        ("Can you test my understanding?", "?"),
                        ("End this lesson", "timer is still running")):
                    box.setText(request)
                    box.returnPressed.emit()
                    await asyncio.sleep(.05)
                    response = next((s for role,s in reversed(chat) if role=="guts"), "")
                    record("tool", request=request, result=response)
                    assert expected in response, response
                    chat.clear()
                assert notes == engine.dashboard.notes_view.toPlainText()
                record("tools verified")
            except Exception as exc:
                record("error", reason=repr(exc))
            finally:
                engine.end_session(True)

        loop.create_task(exercise())
        loop.call_later(35, main.QApplication.instance().quit)

    with tempfile.TemporaryDirectory() as folder, patch.object(main.AppConfig, "load",
            return_value=main.AppConfig(data_dir=Path(folder))), patch.object(
            main.GutsOrchestrator, "start", start_app):
        status = main.main()
        assert status == 0 and [x["event"] for x in results[-2:]] == ["tools verified","closed"], results[-3:]
        record("exit", status=status)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
