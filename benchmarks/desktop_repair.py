"""Launch EDU offscreen with synthetic microphone frames and a silent playback sink."""
import asyncio
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch
import wave

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import numpy as np
import qasync
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer

from core.config import AppConfig
from core.orchestrator import GutsOrchestrator
from ui import dashboard


class Input:
    def __init__(self, **args):
        self.callback = args["callback"]
        self.active = False

    def start(self):
        self.active = True
        self.timer = QTimer()
        self.timer.timeout.connect(lambda: self.feed(np.zeros(800, dtype="float32")))
        self.timer.start(50)

    def stop(self):
        self.timer.stop()
        self.active = False

    def close(self):
        self.active = False

    def feed(self, data):
        for offset in range(0, len(data), 800):
            frame = data[offset:offset+800].reshape(-1, 1)
            self.callback(frame, len(frame), None, None)


async def run(root, log):
    start = time.perf_counter()
    def event(name, **values):
        print(json.dumps(dict(event=name, seconds=time.perf_counter()-start, **values)), file=log, flush=True)

    async def wait_for(condition, limit=45):
        async with asyncio.timeout(limit):
            while not condition():
                await asyncio.sleep(.05)

    dashboard.HAS_WEBENGINE = False
    engine = GutsOrchestrator(AppConfig(data_dir=root))
    engine.dashboard.chat_added.connect(lambda *parts: event("chat", parts=parts))
    engine.player.start = lambda: None
    engine.profile.language = "English"
    engine.profile.onboarding_done = True
    clips = []
    async def sink(text, prepared):
        if not prepared:
            return False
        clips.append(text)
        await asyncio.sleep(.08)
        return True
    engine.tts._play = sink
    floating = engine.floating
    with patch("audio.microphone.sd.InputStream", Input):
        engine.start(asyncio.get_running_loop())
        try:
            engine._guard_timer.stop()
            engine._interrupt_teacher()
            assert not floating._mic_on
            floating.mic_btn.click()
            initial = engine.mic._stream
            assert floating.mic_btn.text() == "Starting…"
            initial.feed(np.zeros(800, dtype="float32"))
            engine._sync_audio_controls()
            assert floating.mic_btn.text() == "Listening"
            floating.mic_btn.click()
            assert not initial.active and not engine.permissions.state.microphone
            floating.mic_btn.click()
            initial.feed(np.ones(800, dtype="float32"))
            assert engine.mic.last_frame is None
            event("mic restart", stale_frame_ignored=True)
            floating.spk_btn.click()
            assert engine.tts.muted and not floating._speaker_on
            engine.dashboard.msg_input.setText("I want to learn AI.")
            engine.dashboard.msg_input.returnPressed.emit()
            await wait_for(lambda: engine.chapter and engine.dashboard.teaching_btn.isEnabled())
            assert engine.chapter["title"] == "Artificial Intelligence"
            assert engine.chapter_gif and len(engine.chapter["notes"]) == 5
            assert not engine.line_tutor.state.narrated_lines and not engine.teaching
            event("typed muted", title=engine.chapter["title"], notes=engine.dashboard.notes_view.toPlainText())
            floating.spk_btn.click()
            assert not engine.tts.muted
            engine._test_speaker()
            await wait_for(lambda: clips and not engine.tts.speaking)
            event("speaker test", clips=len(clips))
            raw = await asyncio.to_thread(engine.tts.synthesizer.wav, "I want to learn AI.")
            with wave.open(io.BytesIO(raw)) as wav:
                data = np.frombuffer(wav.readframes(wav.getnframes()), "<i2") / 32768
                samples = np.interp(np.arange(0,len(data),wav.getframerate()/16000),np.arange(len(data)),data)
            transcripts = []
            original = engine._study_command
            def observe(text):
                transcripts.append(text)
                event("transcript", text=text)
                return original(text)
            engine._study_command = observe
            stream = engine.mic._stream
            stream.feed(np.concatenate([samples, np.zeros(9600)]).astype("float32"))
            await wait_for(lambda: transcripts)
            await wait_for(lambda: engine.teaching)
            await wait_for(lambda: len(clips) >= 3)
            floating.spk_btn.click()
            assert not engine.teaching and not engine.tts.speaking
            event("automatic lesson interrupted", clips=clips, narrated=sorted(engine.line_tutor.state.narrated_lines))
            assert not engine.line_tutor.state.narrated_lines
            floating.spk_btn.click()
            engine.dashboard.msg_input.setText("Ab wapas wahi se start karo.")
            engine.dashboard.msg_input.returnPressed.emit()
            await wait_for(lambda: engine.line_tutor.state.current_index == 1)
            floating.spk_btn.click()
            assert engine.line_tutor.state.narrated_lines == {0}
            event("resume after interruption", position=engine.line_tutor.state.current_index)
            floating.mic_btn.click()
            with patch("audio.microphone.sd.InputStream", side_effect=OSError("Device missing")):
                floating.mic_btn.click()
                assert not floating._mic_on and floating.mic_btn.text()=="Retry mic"
            floating.mic_btn.click()
            assert engine.mic._stream.active
            event("device recovery", physical=False)
            floating.mic_btn.click()
            engine.dashboard.test_mic.emit()
            await wait_for(lambda: engine.audio.manual)
            engine.mic._stream.feed(samples.astype("float32"))
            await wait_for(lambda: engine.mic_test.done())
            assert not engine.mic._running and not engine.audio.manual
            test_result = floating.subtitle_lbl.toPlainText()
            event("mic test", result=test_result, requests=len(transcripts))
            assert "learn" in test_result.lower() and len(transcripts) == 1
            engine.dashboard.notes_view.append("My question about labels")
            original_notes = engine.dashboard.notes_view.toPlainText()
            position = engine.line_tutor.state.current_index
            def send(text):
                engine.dashboard.msg_input.setText(text)
                engine.dashboard.msg_input.returnPressed.emit()
            switch = time.perf_counter()
            send("Change to Python")
            await wait_for(lambda: engine.chapter["title"] != "Artificial Intelligence"
                           and engine.dashboard.teaching_btn.isEnabled(), limit=135)
            event("generation latency", elapsed=time.perf_counter()-switch, within_45s=time.perf_counter()-switch <= 45)
            assert "python" in engine.chapter["title"].lower()
            event("topic switch", chapter=engine.chapter, provider=None if engine.chapter.get("module_origin") else engine.ai.provider.latency)
            send("Return to the previous lesson")
            assert engine.dashboard.notes_view.toPlainText() == original_notes
            assert engine.line_tutor.state.current_index == position
            assert engine.tutor.lesson_topic == "artificial-intelligence"
            event("restored", position=position, edits=True)
            engine.profile.language = "Hinglish"
            previous = engine.notebook_id
            send("Mujhe artificial intelligence basic se seekhna hai, mujhe iske baare mein kuch nahi pata.")
            await wait_for(lambda: engine.notebook_id > previous and engine.dashboard.teaching_btn.isEnabled())
            assert engine.chapter.get("spec_language") == "Hinglish"
            event("Hinglish text", title=engine.chapter["title"], first=engine.chapter["notes"][0]["line"])
        finally:
            engine._session_ended = True
            engine._tick_timer.stop()
            engine._audio_status.stop()
            engine.audio.close()
            engine.tts.shutdown()
            await engine.bridge.shutdown()
            engine.dashboard.hide()
            floating.hide()


if __name__ == "__main__":
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    with qasync.QEventLoop(app) as loop, tempfile.TemporaryDirectory() as folder, Path(sys.argv[1]).open("x") as log:
        asyncio.set_event_loop(loop)
        loop.run_until_complete(run(Path(folder), log))
