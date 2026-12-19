import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from app.cognition.study_intent import ConversationWindow, learning_goal
from app.cognition.lesson_plan import prepare_lesson, validate
from core.conversation import Conversation
from core.gemini_live import GeminiTeacherClient, HAS_GENAI


def test_timeout_replaces_stale_turn_timing():
    from app.providers.local import Ollama, RequestTimeout
    provider = Ollama()
    provider.latency = {"reason": "stop", "output_tokens": 187}

    async def stalled(messages, schema, turn):
        turn["stage"] = "first token"
        raise TimeoutError
        yield

    provider._tokens = stalled
    with pytest.raises(RequestTimeout):
        asyncio.run(anext(provider.stream([])))
    assert provider.latency["reason"] == "timeout"
    assert provider.latency["stage"] == "first token"
    assert "output_tokens" not in provider.latency


def test_live_boundaries(monkeypatch):
    monkeypatch.setattr("core.conversation.HAS_GENAI", True)
    config = SimpleNamespace(live_eligible=False, gemini_api_key="dummy", gemini_live_model="test")
    mic = [True]
    transport = Mock(is_live_connected=True, stop_live=AsyncMock(), send_audio_pcm=AsyncMock())
    factory = Mock(return_value=transport)
    engine = Conversation(Mock(), config, asyncio.create_task, lambda: mic[0], factory)
    chunks = []
    engine.on_audio_chunk = chunks.append

    async def exercise():
        assert not await engine.start("auto", "English", consent=True)
        config.live_eligible = True
        assert not await engine.start("live", "Hindi")
        mic[0] = False
        assert not await engine.start("live", "Hindi", consent=True)
        factory.assert_not_called()
        mic[0] = True
        assert await engine.start("live", "Hinglish", consent=True)
        assert transport.education_only
        await engine.send_audio_pcm(bytes(640))
        transport.on_audio_chunk(b"first")
        mic[0] = False
        await engine.send_audio_pcm(b"blocked")
        transport.on_audio_chunk(b"blocked")
        await engine.stop_live()
        mic[0] = True
        transport.on_audio_chunk(b"late")
        transport.send_audio_pcm.assert_awaited_once_with(bytes(640))
        assert chunks == [b"first"]
        assert await engine.start("auto", "English", consent=True)
        transport.send_audio_pcm.side_effect = ConnectionError
        await engine.send_audio_pcm(b"fail")
        assert engine.mode == "local" and engine.live is None

    asyncio.run(exercise())


@pytest.mark.skipif(not HAS_GENAI, reason="optional SDK")
def test_tool_free_sdk_configuration():
    client = GeminiTeacherClient("")
    client.education_only = True
    cfg = client.build_live_config("Study only")
    assert not cfg.tools
    assert cfg.input_audio_transcription is not None
    assert cfg.output_audio_transcription is not None


@pytest.mark.parametrize("text", ["Much geometry C-Pedna High.", "Much botany Padney High.",
                                  "\u092e\u0941\u091a\u0947 \u0906\u0908 \u0938\u0940\u0915\u0928\u093e \u0939\u0948"])
def test_uncertain_goal(text):
    window = ConversationWindow()
    assert window.clarify_spoken_goal(text)
    assert learning_goal(window.resolve("Botany")).subject == "Botany"


def test_draft_checks_hide_answers():
    from app.cognition.notebook import Notebook, review_notebook
    book = Notebook(title="Plants", clarification="", flow=[], notes=[
        dict(line="Roots", explanation="Roots anchor a plant.", check="Do roots help? Yes.")])
    review_notebook(book, "Plants", "English")
    assert book.notes[0].check == "Do roots help?"


def test_goals():
    assert ConversationWindow().clarify_spoken_goal("mcee ay seekhna hai")
    goal = learning_goal("Help me prepare for my optics exam in Hinglish")
    assert (goal.subject, goal.level, goal.language) == ("optics", "revision", "Hinglish")
    assert learning_goal("I don't know anything about geology").subject == "geology"
    assert learning_goal("Teach me this uploaded chapter").uploaded
    assert not learning_goal("Don't teach me optics")
    assert not ConversationWindow().clarify_spoken_goal("Mujhe physics seekhna hai")


def test_generated_lesson():
    from app.cognition.lesson_plan import notebook_text
    chapter = dict(title="Optics", notes=[dict(line="Light travels", explanation="Follow a ray", check="How?")],
                   clarification="", flow=[], roadmap=["Rays", "Lenses"], worked_example="Trace a ray")
    teacher = Mock(chapter_notes=AsyncMock(return_value=chapter))
    _, text, _ = asyncio.run(prepare_lesson(teacher, "Optics", "", "English", "revision", "detailed"))
    assert all(x in text for x in ("Lenses", "Trace a ray", "Exam revision", "Independent practice"))
    assert not validate({**chapter, "notes":[]})
    outline = {**chapter, "worked_example": "Step-by-step example: Writing a program to print 'Hello, World!'"}
    assert "04  Practice idea" in notebook_text(outline)
