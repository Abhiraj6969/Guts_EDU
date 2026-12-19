from types import SimpleNamespace

import pytest

from app.cognition.classroom_v6 import Session
from app.cognition.notebook import Note, Notebook
from app.cognition.study_notes import bounds, configure, spoken_steps, verify_sections
from app.education.process_examples import ground
from app.education.visual_notes import clean


def plan(**kwargs):
    return Session("Student", "Beginner", "Science", "Water cycle", **kwargs)


@pytest.mark.asyncio
async def test_outline_continuation_only_requests_remaining_topics():
    import json
    from app.cognition.study_notes import complete_outline

    first = Note(heading="First", line="A", explanation="B", check="Which?")
    book = Notebook(
        title="Topic", clarification="", flow=[], roadmap=["First", "Second", "Third"], notes=[first]
    )
    schema = Notebook.model_json_schema()
    configure(schema, plan())

    async def answer(messages, requested):
        assert json.loads(messages[1]["content"])["remaining headings"] == ["Second", "Third"]
        assert requested["properties"]["notes"]["minItems"] == 2
        return json.dumps({"notes": [dict(first.model_dump(), heading=k) for k in ("Second", "Third")]})

    await complete_outline(SimpleNamespace(answer=answer), book, plan(), schema, [{"content": "test"}])
    assert [n.heading for n in book.notes] == book.roadmap


def test_spreading_rate_uses_change_in_distance():
    book = Notebook(
        title="Plate tectonics",
        clarification="",
        flow=[],
        worked_example="Estimate the spreading rate using ridge length.",
        notes=[],
    )
    ground(book, "Plate tectonics", "English")
    assert "3 cm per year" in book.example_result and "60 cm" in book.worked_example


def test_recognition_prefers_installed_small_and_falls_back(monkeypatch):
    import io
    import wave
    import faster_whisper
    from app.voice.local import Recognizer

    monkeypatch.delenv("GUTS_WHISPER_MODEL", raising=False)
    calls = []

    def fake(name, **kwargs):
        assert kwargs["local_files_only"]
        calls.append(name)
        if name == "small":
            raise FileNotFoundError
        return object()

    monkeypatch.setattr(faster_whisper, "WhisperModel", fake)
    audio = io.BytesIO()
    with wave.open(audio, "wb") as w:
        w.setparams((1, 2, 16000, 0, "NONE", "none"))
    r = Recognizer()
    for lang in ("hi", "mixed", "en"):
        assert r.transcribe(audio.getvalue(), lang) == ""
    assert calls == ["small", "base"]


def test_count_by_intent():
    assert bounds(plan(mode="Overview")) == (2, 4)
    assert bounds(plan(minutes=10)) == (2, 5)
    schema = Notebook.model_json_schema()
    configure(schema, plan(instructions="8 sections please"))
    assert schema["properties"]["notes"]["minItems"] == schema["properties"]["notes"]["maxItems"] == 8
    assert "example" in schema["$defs"]["Note"]["required"]
    assert "mistake" in schema["$defs"]["Note"]["required"]


def test_missing_duplicate_and_misleading_content():
    book = Notebook(
        title="Water cycle",
        clarification="",
        flow=[],
        notes=[
            Note(
                heading=k,
                line="ice moves downhill",
                example="ex",
                explanation="test",
                mistake="error",
                check="why?",
                speech="test",
            )
            for k in ("Evaporation", "Condensation", "Sublimation")
        ],
    )
    with pytest.raises(ValueError):
        verify_sections(book, plan())
    ground(book, "Water cycle", "English")
    verify_sections(book, plan())
    assert "directly" in book.notes[2].line
    book.notes[-1].example = book.notes[0].example
    with pytest.raises(ValueError):
        verify_sections(book, plan())


def test_language_and_markup():
    page = SimpleNamespace(
        speech="Think of a puddle. Where did the water go?", definition="", explanation="", example=""
    )
    assert not spoken_steps(page, "Hinglish", "English")
    assert len(spoken_steps(page, "English", "English")) == 2
    page.speech = "सोचो ये water कहाँ गया?"
    assert spoken_steps(page, "Hinglish", "English")
    assert "<img" not in clean("==<img src=x>==")
    assert "background-color" in clean("==Vapour==")
