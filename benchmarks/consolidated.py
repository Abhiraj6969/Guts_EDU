"""Real main() twice with a disposable profile, synthetic devices and real Ollama."""
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import main
from benchmarks.desktop_repair import Input
from app.providers import local
from ui import dashboard


def launch(root, output, restart):
    dashboard.HAS_WEBENGINE = False
    original = main.GutsOrchestrator.start
    start = time.perf_counter()
    events = []
    missing = "guts-edu-uninstalled:probe"

    def record(event, **fields):
        events.append(event)
        with output.open("a", encoding="utf8") as f:
            print(json.dumps(dict(event=event, restart=restart, s=time.perf_counter()-start, **fields)), file=f)

    def run(engine, loop):
        engine.player.start = lambda: None
        engine.profile.parent_accountability = False
        engine.session_finished.connect(lambda: record("closed"))
        clips = []
        async def sink(text, prepared):
            if not prepared:
                return False
            clips.append(text)
            record("prepared", text=text)
            await asyncio.sleep(.4)
            return True
        engine.tts._play = sink
        messages = []
        def observe(role, message):
            messages.append((role, message))
            record("chat", role=role, text=message)
        engine.dashboard.chat_added.connect(observe)
        original(engine, loop)
        async def wait(predicate):
            async with asyncio.timeout(50):
                while not predicate():
                    await asyncio.sleep(.04)
        def send(text):
            box = engine.dashboard.msg_input
            box.setText(text)
            box.returnPressed.emit()

        async def exercise():
            try:
                if not engine.profile.onboarding_done:
                    engine.onboarding.name_edit.setText("Synthetic Learner")
                    engine.onboarding.lang_combo.setCurrentText("English")
                    engine.onboarding.start_btn.click()
                engine._guard_timer.stop()
                assert engine.dashboard.isVisible() and not engine.permissions.state.microphone
                if restart:
                    with engine.db.connection() as db:
                        report = db.execute("SELECT body FROM session_reports WHERE session_id=?", (1,)).fetchone()
                        assert report and report[0]
                    record("restored report", report=report[0])
                    return
                f = engine.floating
                assert not engine.tts.muted
                f.mic_btn.click()
                await wait(lambda: f.mic_btn.text()=="Listening")
                f.mic_btn.click()
                assert not engine.permissions.state.microphone
                record("mic toggled")
                engine._interrupt_teacher()
                f.spk_btn.click()
                assert engine.tts.muted
                provider = engine.ai.provider
                if missing in (await engine.resources.snapshot())["installed"]:
                    raise RuntimeError("Probe tag already exists")
                provider.selected_model = missing
                send("How does evaporation cool water? Use two short sentences.")
                await wait(lambda: engine.typed_task and engine.typed_task.done())
                assert provider.last_recovery and provider.selected_model == "qwen3:1.7b"
                assert messages[-1][0]=="guts" and "unavailable" not in messages[-1][1].lower()
                record("recovered", recovery=provider.last_recovery, timing=provider.latency)
                f.spk_btn.click()
                send("Teach me artificial intelligence from scratch")
                await wait(lambda: engine.teaching and len(clips)>=2)
                assert "80%" in engine.dashboard.notes_view.toPlainText()
                send("Pause teaching")
                assert not engine.teaching
                position = engine.line_tutor.state.current_index
                send("What is the difference between a label and a prediction? Give a short example.")
                await wait(lambda: engine.typed_task and engine.typed_task.done())
                assert messages[-1][0]=="guts" and "unavailable" not in messages[-1][1].lower()
                send("Continue where we left off")
                await wait(lambda: engine.teaching)
                assert position == engine.line_tutor.state.current_index
                send("Pause teaching")
                engine.dashboard.notes_view.append("My personal example")
                edited = engine.dashboard.notes_view.toPlainText()
                send("Change to Python")
                await wait(lambda: "Python" in engine.chapter["title"] and engine.dashboard.teaching_btn.isEnabled())
                send("Return to the previous lesson")
                assert edited == engine.dashboard.notes_view.toPlainText()
                assert position == engine.line_tutor.state.current_index
                record("restored lesson", position=position)
            except Exception as exc:
                record("failed", error=repr(exc))
            finally:
                engine.end_session(True)
        loop.create_task(exercise())
        loop.call_later(175,main.QApplication.instance().quit)

    with patch.object(main.AppConfig,"load",return_value=main.AppConfig(data_dir=root)), patch.object(
            main.GutsOrchestrator,"start",run), patch("audio.microphone.sd.InputStream",Input), patch.dict(
            local.LOCAL_ALTERNATES,{missing:"qwen3:1.7b"}):
        code = main.main(classic=True)
        assert code == 0 and events[-1]=="closed" and "failed" not in events, events
        record("exit", code=code)


if __name__ == "__main__":
    path = Path(sys.argv[1])
    if len(sys.argv)==4:
        launch(Path(sys.argv[2]),path,sys.argv[3]=="restart")
    else:
        path.touch(exist_ok=False)
        with tempfile.TemporaryDirectory() as folder:
            for mode in ("first","restart"):
                subprocess.run([sys.executable,"-m","benchmarks.consolidated",str(path),folder,mode],
                               timeout=200,check=True)
