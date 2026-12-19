from collections import Counter
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.cognition.guts_tutor import VOICE, clean_reply, cue, instruction
from app.education.ml_course import introductory, pages, predict
from benchmarks.ml_quality import checks, records


def test_reference():
    rows = checks()
    assert Counter(r["group"] for r in rows) == {
        "assessment": 30,
        "correction": 20,
        "knowledge": 50,
        "math": 20,
        "visual": 20,
    }
    assert all(r["ok"] for r in rows)
    assert len(list(records())) == 15
    assert introductory("ML", "Module 1") and not introductory("History", "Introduction")
    for h in (-1, 9, 1.5, True):
        with pytest.raises(ValueError):
            predict(h)


def test_delivery():
    assert cue("samajh nahi aaya") == "patient"
    assert cue("I'm stuck, why?") == "patient"
    assert cue("i solved it") == "bright"
    assert cue("haha") == "playful"
    assert instruction("one more", ["incorrect"], 1)[0] == "patient"
    assert clean_reply("[smiles] *pauses* X = [[6]]") == "X = [[6]]"


def test_live_policy():
    from audio.guts_voice_engine import build_fast_live_config

    cfg = build_fast_live_config("test", "lesson", [])
    assert VOICE in cfg.system_instruction
    assert cfg.speech_config.voice_config.prebuilt_voice_config.voice_name == "Fenrir"


@pytest.mark.asyncio
async def test_tutor():
    from app.cognition.classroom_v6 import Session
    from ui.classroom_v6 import Classroom

    s = Session("Demo", "Beginner", "Machine Learning", "ML", teaching="English")
    ai = AsyncMock(return_value="[smiles] A cat has a label.")
    said = []
    w = SimpleNamespace(
        index=0,
        pages=pages(s),
        plan=s,
        epoch=1,
        engine=SimpleNamespace(ai=SimpleNamespace(ask_text=ai)),
        say=lambda t, done, delivery: said.append((t, delivery)),
    )

    async def ask(q):
        Classroom.ask(w, q)
        await w.work
        return ai.await_args.args

    assert VOICE in (await ask("I am confused"))[0]
    assert said == [("A cat has a label.", "patient")]
    assert "A cat has a label" in (await ask("Why?"))[1]
    w.index = 1
    assert "A cat has a label" not in (await ask("Why?"))[1]

    async def stale(*args):
        w.epoch += 1
        return "Expired."

    ai.side_effect = stale
    await ask("Explain")
    assert len(said) == 3
