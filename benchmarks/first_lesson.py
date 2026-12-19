"""Real-time first-session desktop acceptance exercise with local synthetic speech."""

import asyncio
import json
import os
import re
import sys
import subprocess
import tempfile
import time
import wave
from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock, Mock

os.environ["QT_QPA_PLATFORM"] = "offscreen"

import fitz
import httpx
import qasync
from PySide6.QtWidgets import QApplication

from core.config import AppConfig
from core.orchestrator import GutsOrchestrator
from ui import dashboard
from app.providers.runtime import BASE
from benchmarks.residency import inventory
from benchmarks.lease_probe import awake_seconds

SOURCE = [
    "An artificial neural network learns patterns from examples.",
    "An input is a number describing an example, such as the brightness of a pixel.",
    "A weight controls how strongly an input affects a neuron.",
    "A neuron combines weighted inputs and a bias, then applies an activation function.",
    "For input 3, weight 2 and bias 1, the weighted sum is 7.",
    "During training the network compares a prediction with the label and adjusts the weights.",
    "A test set contains unseen examples used to check how well the network generalizes.",
]


async def run(root, out, index_probe=False):
    cfg = AppConfig(data_dir=root)
    eng = GutsOrchestrator(cfg)
    eng.player.start = Mock()
    eng.mic.start = Mock(return_value=True)
    eng.permissions.set_microphone(True)  # This harness injects synthetic WAVs only.
    eng.ui.inform = AsyncMock()
    successful_audio = []
    active_turn = {}

    async def silent_device(text, prepared):
        if not prepared:
            return False
        if active_turn and not active_turn.get("audio") and text.strip() and text in active_turn.get("visible",""):
            active_turn["audio"] = True
            event("prepared speech", question=active_turn["question"], text=text,
                  since_request_s=time.perf_counter()-active_turn["start"])
        with wave.open(BytesIO(prepared[0])) as clip:
            seconds = clip.getnframes() / clip.getframerate()
        await asyncio.sleep(seconds)
        successful_audio.append(seconds)
        return True

    eng.tts._play = silent_device
    done = asyncio.Event()
    eng.session_finished.connect(done.set)
    start = time.monotonic()

    def event(label, **values):
        line = json.dumps(
            {"elapsed_s": round(time.monotonic() - start, 2), "event": label, **values}, ensure_ascii=False
        )
        with (out / "events.jsonl").open("a", encoding="utf8") as f:
            f.write(line + "\n")
        print(line.encode("ascii", "backslashreplace").decode(), flush=True)

    def send(text):
        eng.dashboard.msg_input.setText(text)
        eng.dashboard.msg_input.returnPressed.emit()

    async def residency(label):
        async with httpx.AsyncClient(base_url=BASE, trust_env=False, timeout=5) as client:
            try:
                event("runtime snapshot", boundary=label, models=await inventory(client))
            except httpx.HTTPError as exc:
                event("runtime snapshot", boundary=label, error=type(exc).__name__)

    async def wait_until(predicate, limit):
        async with asyncio.timeout(limit):
            while not predicate():
                await asyncio.sleep(0.25)

    async def at(seconds):
        while eng.timer.elapsed_seconds < seconds and not done.is_set():
            await asyncio.sleep(0.5)

    async def turn(text):
        await residency("before " + text)
        started = time.perf_counter()
        active_turn.clear()
        active_turn.update(start=started,question=text)
        stages = {}
        awake = awake_seconds()
        def mark(name):
            stages.setdefault(name, time.perf_counter() - started)

        router = eng.tutor.router.route
        context = eng.tutor._context
        dispatch = eng.ai.provider._open_chat
        subtitle = eng.floating.set_subtitle
        editor = eng.floating.subtitle_lbl
        paint = editor.paintEvent
        latest = [None]

        def routed(*args, **kwargs):
            mark("routing_start")
            result = router(*args, **kwargs)
            mark("routing_end")
            return result

        def build(*args, **kwargs):
            mark("context_start")
            result = context(*args, **kwargs)
            mark("context_end")
            return result

        async def sent(*args, **kwargs):
            mark("provider_dispatch")
            return await dispatch(*args, **kwargs)

        def show(value):
            active_turn["visible"] = value
            if "provider_dispatch" in stages and value.strip():
                latest[0] = value
                mark("subtitle_update")
                if len(value.split()) >= 5 and "first_phrase" not in stages:
                    mark("first_phrase")
                    stages["phrase_text"] = value[:160]
            subtitle(value)

        def painted(event):
            paint(event)
            if latest[0] and editor.toPlainText() == latest[0]:
                mark("offscreen_paint")

        eng.tutor.router.route = routed
        previous_metrics = eng.ai.provider.latency
        eng.tutor._context = build
        eng.ai.provider._open_chat = sent
        eng.floating.set_subtitle = show
        editor.paintEvent = painted
        try:
            send(text)
            if eng.typed_task and not eng.typed_task.done():
                await eng.typed_task
            mark("turn_complete")
            await asyncio.sleep(.04)
        finally:
            eng.tutor.router.route = router
            eng.tutor._context = context
            eng.ai.provider._open_chat = dispatch
            eng.floating.set_subtitle = subtitle
            editor.paintEvent = paint
            if awake is not None:
                stages["awake_s"] = awake_seconds() - awake
            event("desktop timing", question=text, stages=stages,
                  provider=eng.ai.provider.latency if "provider_dispatch" in stages
                  and eng.ai.provider.latency is not previous_metrics else None)
            await residency("after " + text)

    eng.start(asyncio.get_running_loop())
    form = eng.onboarding
    assert not eng.profile.onboarding_done
    form.name_edit.setText("Sam Example")
    form.lang_combo.setCurrentText("English")
    form.level_combo.setCurrentText("School")
    form.depth_combo.setCurrentText("Overview")
    form.duration_combo.setCurrentText("10 min")
    form.start_btn.click()
    assert eng.timer.planned_seconds == 600
    event("first-time onboarding", planned_seconds=eng.timer.planned_seconds)
    await turn("Good morning, GUTS!")
    pdf = root / "Neural networks.pdf"
    with fitz.open() as doc:
        for section in (SOURCE[:3], SOURCE[3:5], SOURCE[5:]):
            page = doc.new_page()
            page.insert_textbox(fitz.Rect(45, 45, 540, 740), "\n\n".join(section))
        doc.save(pdf)
    await residency("before import")
    await eng._import_material("Neural networks for a first-time learner", str(pdf), "pdf", eng.import_id)
    await residency("after import with indexing scheduled")
    assert eng.chapter and eng.chapter["notes"]
    event("notebook", notes=len(eng.chapter["notes"]), diagram=bool(eng.chapter_gif))
    if index_probe:
        # Join the already scheduled index task through its serialized batch lock.
        await asyncio.sleep(0)
        async with asyncio.timeout(120):
            async with eng.hybrid_search.index_slot:
                pass
        await turn("I have never studied this before. In two short sentences, why does a network need training?")
        await verify_restart(eng.db.db_path, out)
        event("index probe complete")
        return
    (out / "notebook.txt").write_text(eng.dashboard.notes_view.toPlainText(), encoding="utf8")
    eng.dashboard.teaching_btn.click()
    await wait_until(lambda: eng.teaching, 3)
    await asyncio.sleep(2)
    send("pause teaching")
    event("pause teaching", paused=not eng.teaching)
    send("resume teaching")
    await wait_until(lambda: bool(eng.review_prompt), 200)
    event("first recall prompt", question=eng.review_prompt)
    with eng.db.connection() as db:
        expected = db.execute("SELECT count(*) FROM passage_locations WHERE length>0").fetchone()[0]
        saved = db.execute("SELECT count(*) FROM passage_vectors").fetchone()[0]
    event("index progress", expected=expected, saved=saved)
    send("I think a weight controls how much an input matters. I am still learning.")
    await wait_until(lambda: bool(eng.review_prompt) or (not eng.teaching and eng.review_finished), 180)
    event("second recall prompt", question=eng.review_prompt)
    if eng.review_prompt:
        send("Training changes the weights to reduce errors on examples.")
        await wait_until(lambda: eng.generation_task is None, 75)
    await at(245)
    for expected_skill, scripted_answer in (("inputs","A weight controls how much an input matters."),
                                             ("weights","It multiplies the input."),
                                             ("bias","A multiplier.")):
        send("quiz me")
        assert eng.assessment.questions[eng.review_prompt].skill_id == expected_skill
        send(scripted_answer)
        await wait_until(lambda: not eng.review_prompt,3)
        await asyncio.sleep(.1)
    event("lesson-specific quiz", skills=["inputs","weights","bias"])
    send("find in my notes weighted sum")
    await wait_until(lambda: "7" in eng.dashboard.source_view.toPlainText(), 10)
    event("source lookup", text=eng.dashboard.source_view.toPlainText()[:500])
    await turn("Calculate 3*2+1")
    await turn("I have never studied this before. In two short sentences, why does a network need training?")
    event("beginner follow-up")
    await at(282)
    await turn("Give a two sentence explanation of how data quality affects learning from noisy labels.")
    await at(320)
    raw = await asyncio.to_thread(eng.tts.synthesizer.wav, "What is a weight?")
    await residency("before English voice")
    await eng._handle_voice_phrase(raw)
    await residency("after English voice")
    event("voice question", bytes=len(raw))
    for preference, utterance in (("Hindi","न्यूरल नेटवर्क कैसे सीखता है?"),("Hinglish","इस example में weight क्या करता है?")):
        eng.profile.language=preference
        clip=await asyncio.to_thread(eng.tts.synthesizer.wav,utterance)
        await residency("before " + preference + " voice")
        await eng._handle_voice_phrase(clip)
        await residency("after " + preference + " voice")
        event("multilingual voice probe",language=preference)
    eng.profile.language="English"
    await at(385)
    send("practice multiplication")
    question = eng.practice_quiz["question"]
    nums = re.findall(r"\d+", question)
    send(str(int(nums[0]) * int(nums[1])))
    send("practice addition")
    send("-9999")
    send("show my revision plan")
    event("adaptive practice", example=question)
    send("time left")
    send("pause timer")
    prior = eng.timer.elapsed_seconds
    await asyncio.sleep(3)
    event("pause timer", active_seconds_unchanged=eng.timer.elapsed_seconds == prior)
    send("resume timer")
    prior = eng.timer.elapsed_seconds
    break_started = time.monotonic()
    eng._start_break(3)
    await wait_until(lambda: not eng.timer.on_break, 8)
    event("break accounting", active_delta=eng.timer.elapsed_seconds-prior,
          wall_seconds=time.monotonic()-break_started)
    await at(445)
    await turn(
        "What is the difference between training examples and new test examples? Give a short example."
    )
    await eng._save_notebook_export()
    eng._write_history(out / "conversation.txt")
    event("exports", files=[p.name for p in cfg.exports_dir.iterdir()])
    await at(520)
    await turn(
        "I think a neural network memorizes every answer. Is that always true? Give me a short correction."
    )
    await at(565)
    send("time left")
    event("closing recall", elapsed_study_seconds=eng.timer.elapsed_seconds)
    await asyncio.wait_for(done.wait(), max(100, eng.timer.remaining_seconds + 120))
    with eng.db.connection() as db:
        report = db.execute(
            "SELECT body FROM session_reports WHERE session_id=?", (eng.session_id,)
        ).fetchone()[0]
        status = db.execute("SELECT status FROM study_sessions WHERE id=?", (eng.session_id,)).fetchone()[0]
        queued = db.execute("SELECT count(*) FROM report_outbox").fetchone()[0]
        vectors = db.execute("SELECT count(*) FROM passage_vectors").fetchone()[0]
    (out / "session-report.txt").write_text(report, encoding="utf8")
    eng._write_history(out / "conversation.txt")
    event(
        "closed",
        active_seconds=eng.timer.elapsed_seconds,
        status=status,
        outbox=queued,
        vectors=vectors,
        rendered_audio_clips=len(successful_audio),
        simulated_playback_seconds=round(sum(successful_audio), 1),
    )
    assert status == "completed" and eng.timer.elapsed_seconds == 600 and queued == 0
    await verify_restart(eng.db.db_path, out)


async def verify_restart(db_path, out):
    with (out / "restart.json").open("x", encoding="utf-8") as log:
        await asyncio.to_thread(subprocess.run, [sys.executable, "-m", "benchmarks.classroom_index",
                                str(db_path)], stdout=log, check=True, timeout=120)


def main():
    dashboard.HAS_WEBENGINE = False
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=False)
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    with tempfile.TemporaryDirectory() as temp, qasync.QEventLoop(app) as loop:
        asyncio.set_event_loop(loop)
        loop.run_until_complete(run(Path(temp), out, "--index-probe" in sys.argv[2:]))


if __name__ == "__main__":
    main()
