import asyncio
from unittest.mock import Mock

import pytest
from app.education.assessment import QuestionAwareAssessmentEngine
from app.education.verified_lessons import NN, SPECS
from app.cognition.notebook import chapter


@pytest.mark.parametrize(
    "skill, answer, expected",
    [
        ("inputs", "I think a weight controls how much an input matters. I am still learning.", "OFF_TOPIC"),
        ("weights", "Training changes the weights to reduce errors on examples.", "PARTIALLY_CORRECT"),
        ("inputs", "The brightness of a pixel in an image.", "CORRECT"),
        ("inputs", "A picture.", "PARTIALLY_CORRECT"),
        ("testing", "They change.", "INCORRECT"),
        ("inputs", "I don't understand this topic.", "NO_ANSWER"),
        ("testing", "Maybe they stay fixed or maybe they change.", "AMBIGUOUS"),
        ("testing", "They do not stay fixed.", "NEEDS_CLARIFICATION"),
        ("weighted-sum", "-7", "INCORRECT"),
        ("weighted-sum", "7.9", "INCORRECT"),
    ],
)
def test_concept_evidence(skill, answer, expected):
    engine = QuestionAwareAssessmentEngine(NN, "session-1")
    question = next(c.question for c in NN.concepts if c.skill == skill)
    result = engine.assess(question, answer)
    assert result.classification == expected
    assert result.original == answer and all(s in answer for s in result.evidence)
    assert result.mastery_eligible == (expected in ("CORRECT", "INCORRECT"))
    assert result.rubric.source


@pytest.mark.parametrize("spec", SPECS, ids=lambda spec: spec.topic)
def test_notes_quiz_share_specification(spec):
    result = asyncio.run(chapter(None, spec.title, "", "English"))
    assert result["spec_id"] == spec.topic
    engine = QuestionAwareAssessmentEngine(spec, "lesson-1")
    assert all(n["check"] in engine.questions for n in result["notes"])
    if spec == NN:
        assert "3 × 2 + 1 = 7" in result["notes"][3]["explanation"]
        assert result["flow"][-1] == "Evaluate on held-out test examples without changing weights."


def test_desktop_quiz_report_and_mixed_practice(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QApplication
    from ui import dashboard
    from core.orchestrator import GutsOrchestrator
    from core.config import AppConfig

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(dashboard, "HAS_WEBENGINE", False)
    engine = GutsOrchestrator(AppConfig(data_dir=tmp_path))
    engine.profile.language = "English"
    engine.tts.speak = Mock()
    engine.session_id = engine.store.create_session(10)

    async def exercise():
        await engine._prepare_chapter("Neural networks for beginners")
        for answer in ("A weight controls how much an input matters.", "It multiplies the input."):
            assert engine._lesson_control("quiz me")
            await engine._review_answer(engine.review_prompt, answer)
        assert engine._lesson_control("practice addition")
        assert engine._lesson_control("-9999")
        body = engine.reporter.finish(
            engine.profile, engine.session_id, engine.timer, engine.topics_covered, 0, True
        )
        assert "inputs: off topic" in body and "weights: correct" in body
        assert "neural-networks/weights: 60%" in body
        assert "neural-networks/inputs:" not in body
        assert "0/1 correct" in body and "What would be an example of an input" in body

    try:
        asyncio.run(exercise())
    finally:
        engine.tts.shutdown()
    assert app


def test_monotonic_accounting_without_timer_callbacks():
    from focus.timer import StudyTimer

    now = [1.0]
    timer = StudyTimer(1, clock=lambda: now[0])
    now[0] += 10.5
    timer.start_break()
    now[0] += 2
    timer.set_paused(True)
    now[0] += 3
    timer.set_paused(False)
    now[0] += 1
    timer.end_break()
    now[0] += 51
    timer.close()
    now[0] += 2
    timer.sync()
    assert timer.elapsed_seconds == 60
    assert timer.times == {"active": 60, "paused": 3, "study_break": 3, "closing": 3.5}
    assert sum(timer.times.values()) == timer.last - timer.started


def test_speech_abstains_on_prompt_echo_but_preserves_short_commands():
    from types import SimpleNamespace
    from app.voice.local import checked_transcript, UncertainSpeech

    def segment(text, logprob):
        return SimpleNamespace(text=text, avg_logprob=logprob, no_speech_prob=0.01)

    with pytest.raises(UncertainSpeech):
        checked_transcript([segment("अध्यन।", -0.2)], True, 2)
    with pytest.raises(UncertainSpeech):
        checked_transcript([segment("weight", -1.4)], True, 2)
    assert checked_transcript([segment("pause", -0.1)], True, 0.7) == "pause"


def test_concise_reply_and_specific_lesson_requests():
    from app.core.concise import concise_answer, sentence_limit
    from app.education.verified_lessons import match_lesson

    assert match_lesson("density of the blue cube in my experiment") is None
    for fragment in ("Great", "Great question!", "Sure, ", "Of cour"):
        assert concise_answer(fragment, 1, streaming=True) == ""
    assert concise_answer("Sure, ice floats", 1, streaming=True) == "ice floats"
    assert concise_answer("Ice floats. Extra", 1, streaming=True) == "Ice floats."
    assert concise_answer("Ice floats. 2", 1, streaming=True) == "Ice floats."
    limit = sentence_limit("Explain this in two short sentences.")
    assert sentence_limit("Give me a short correction.") == 2
    assert sentence_limit("Give a brief correction in one sentence.") == 1
    assert (
        concise_answer("Great question! Learn from data. Test on new data. What do you think?", limit)
        == "Learn from data. Test on new data."
    )


@pytest.mark.asyncio
async def test_cancel_during_audio_delivery_closes_provider_in_same_task():
    from app.voice.stream import generate

    producer_closed = []

    async def stream(messages):
        owner = asyncio.current_task()
        try:
            yield "One. Two."
        finally:
            producer_closed.append(asyncio.current_task() is owner)

    provider = Mock(stream=stream)
    entered = asyncio.Event()

    async def send(sentence):
        entered.set()
        await asyncio.Event().wait()

    task = asyncio.create_task(generate(provider, [], send))
    await asyncio.wait_for(entered.wait(), 2)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert producer_closed == [True]


def test_uploaded_worked_examples_require_matching_math_and_reference():
    for total, expected in ((13, True), (14, False)):
        source = f"[1] Handout / page 2\nFor input 4, weight 3 and bias 1, the weighted sum is {total}."
        note = NN.notebook(source)["notes"][3]
        assert ("source" in note) == expected
        if expected:
            assert "4 × 3 + (1) = 13" in note["explanation"] and "page 2" in note["source"]


def test_hinglish_neural_network_lesson_and_evidence():
    from app.education.hinglish import HINGLISH_NN

    book = asyncio.run(chapter(None, "Neural networks", "", "Hinglish"))
    assert book["spec_language"] == "Hinglish" and "3 × 2 + 1 = 7" in book["notes"][3]["explanation"]
    engine = QuestionAwareAssessmentEngine(HINGLISH_NN, "lesson")
    concept = book["notes"][5]["check"]
    wrong = engine.assess(concept, "update hote hain")
    assert wrong.classification == "INCORRECT" and wrong.evidence == ["update hote hain"]
    assert engine.assess(concept, "fixed रहते हैं।").classification == "CORRECT"


@pytest.mark.parametrize(
    "title,answer,skill,language",
    [
        ("DNS", "an IP address", "dns", "English"),
        ("Density", "volume divided by mass", "density", "English"),
        ("Neural networks", "pixel ki brightness", "inputs", "Hinglish"),
    ],
)
def test_other_classroom_quizzes_save_report(tmp_path, monkeypatch, title, answer, skill, language):
    from PySide6.QtWidgets import QApplication
    from ui import dashboard
    from core.orchestrator import GutsOrchestrator
    from core.config import AppConfig

    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(dashboard, "HAS_WEBENGINE", False)
    engine = GutsOrchestrator(AppConfig(data_dir=tmp_path))
    engine.profile.language = language
    engine.tts.speak = Mock()
    engine.session_id = engine.store.create_session(10)

    async def exercise():
        await engine._prepare_chapter(title)
        assert engine._lesson_control("quiz me")
        await engine._review_answer(engine.review_prompt, answer)
        result = engine.reporter.finish(
            engine.profile, engine.session_id, engine.timer, engine.topics_covered, 0, True
        )
        assert skill + ": " + ("incorrect" if title == "Density" else "correct") in result
        assert engine.config.exports_dir.joinpath("session-1.txt").exists()

    try:
        asyncio.run(exercise())
    finally:
        engine.tts.shutdown()
        engine.vision.close()
    assert app
