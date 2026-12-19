import asyncio
import json
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock

import pytest
from app.cognition.classroom_v6 import Page
from app.education.ml_course import CODE, pages
from ui import slide_lesson as lesson, ml_teacher
from ui.classroom_v6 import Classroom


def sample():
    return Page("Learning", "A model learns from observations.",
                "1. Types: supervised and unsupervised.\n2. Methods: fitting a line.\n"
                "3. Mechanism: reduce error.\n4. Applications: estimation.\n"
                "| Input | Output |\n| --- | --- |\n| Hours | Marks |\n> Exam tip: specify units.",
                "Use five hours. Predict the marks.", "Never train on the test set.",
                "Which rows are held out?", "A short summary.", "", "local",
                narrated=True, flow="Collect → Fit → Test", images=[{"title":"Scatter plot"}])


def setup(monkeypatch, page, lang="English"):
    spoken, callbacks = [], []
    timer = NS(singleShot=lambda delay, fn: fn())
    monkeypatch.setattr(lesson, "QTimer", timer)
    monkeypatch.setattr(ml_teacher, "QTimer", timer)
    def say(text, done=None, **kwargs):
        spoken.append(text)
        if done:
            callbacks.append(done)
    room = NS(pages=[page], index=0, plan=NS(mode="Detailed", teaching=lang, level="School"),
              ml_language=None, ml_position=None, engine=NS(ai=NS(provider=None)),
              started=1, epoch=1, tts=NS(muted=True), refresh=lambda: None,
              slide=NS(setHtml=lambda s: None), log=NS(append=lambda s: None), say=say)
    room.wait = lambda: Classroom.wait(room)
    room.walkthrough = lesson.Walkthrough(room, page)
    return room, spoken, callbacks


@pytest.mark.parametrize("language", ["English","Hinglish","Hindi"])
@pytest.mark.parametrize("narrated", [True,False])
def test_read_then_explain_before_question(monkeypatch, language, narrated):
    page = sample()
    page.narrated = narrated
    room, spoken, queue = setup(monkeypatch, page, language)
    lesson_plan = room.walkthrough
    lesson_plan.extras = {i: f"Explain {i}" for i in range(len(lesson_plan.parts))}
    lesson_plan.run()
    for i, part in enumerate(lesson_plan.parts):
        assert spoken[-1] == part.text and room.phase == "Reading"
        queue.pop(0)()
        assert spoken[-1] == f"Explain {i}" and room.phase == "Explaining"
        assert page.question not in " ".join(spoken)
        queue.pop(0)()
    assert room.phase == "Waiting" and not queue and room.index == 0
    assert page.question in spoken[-1]
    assert any(s in spoken[-1] for s in ("ask me", "doubt", "संदेह"))
    for key in ("Types:", "Methods:", "Mechanism:", "Applications:", "Input: Hours",
                "Output: Marks", "specify units", "five hours", "test set", "Collect, Fit, Test", "Scatter plot"):
        assert key in " ".join(spoken[:-1])


def test_interrupted_then_resume(monkeypatch):
    room, spoken, queue = setup(monkeypatch, sample())
    room.walkthrough.run()
    queue.pop(0)()
    room.epoch += 1
    queue.pop(0)()
    assert len(spoken) == 2
    room.wait()
    assert spoken[2] == spoken[1]
    while queue:
        queue.pop(0)()
    assert room.phase == "Waiting"
    assert sum("Which rows" in s for s in spoken) == 1


@pytest.mark.asyncio
async def test_generated_pairs_and_offline_recovery(monkeypatch):
    room, spoken, queue = setup(monkeypatch, sample(), "Hinglish")
    room.tts.muted = False
    provider = NS(answer=AsyncMock(return_value=json.dumps(
        {"0":"Ye model examples se seekhta hai.", "1":"Next slide?", "2":"क्या", "3":None})))
    room.engine.ai.provider = provider
    room.walkthrough.run()
    await room.walkthrough.task
    assert room.walkthrough.extras == {0:"Ye model examples se seekhta hai."}
    while queue:
        queue.pop(0)()
    assert spoken[1] == room.walkthrough.extras[0]
    assert "doubt" in spoken[-1]
    assert provider.answer.await_count == 1
    provider.answer.side_effect = TimeoutError
    await room.walkthrough.prepare(provider)
    assert not room.walkthrough.extras
    assert all(lesson.fallback(p, sample(), "English") for p in room.walkthrough.parts)


def test_code_read_in_order_before_question(monkeypatch):
    page = pages(NS(level="School", mode="Detailed"))[4]
    room, spoken, queue = setup(monkeypatch, page)
    room.walkthrough.run()
    while queue:
        queue.pop(0)()
    indices = [spoken.index(line) for line in CODE]
    assert all(b-a == 2 for a,b in zip(indices,indices[1:]))
    assert page.question in spoken[-1] and "ask me" in spoken[-1]
    assert room.walkthrough.complete
