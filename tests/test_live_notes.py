import json
import pytest

from app.cognition.live_notes import NotebookStream, live_notes, safe_markdown
from app.providers.local import Ollama
from app.cognition.classroom_v6 import StudySessionConfig


def test_standby_not_charged(monkeypatch):
    from focus import timer
    from types import SimpleNamespace

    ticks = iter([100_000_000, 120_000_000])

    def read(pointer):
        pointer._obj.value = next(ticks)
        return True

    monkeypatch.setattr(timer, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setattr(
        timer.ctypes,
        "windll",
        SimpleNamespace(kernel32=SimpleNamespace(QueryUnbiasedInterruptTime=read)),
        raising=False,
    )
    start = timer.study_seconds()
    assert timer.study_seconds() - start == 2


def test_parser_displays_partial_and_escaped_strings():
    text = json.dumps(
        dict(
            title="Slopes",
            roadmap=["1. Start", "2. Finish"],
            flow=["private label"],
            notes=[dict(line="Line", explanation='3 "metres"\nहिंदी', check="How?")],
            example_result="7",
        ),
        ensure_ascii=True,
    )
    parser = NotebookStream()
    prefixes = []
    for ch in text:
        parser.feed(ch)
        prefixes.append(parser.markdown())
    assert "# Slo" in prefixes
    assert '3 "metres"\nहिंदी' in prefixes[-1]
    assert "- Start" in prefixes[-1] and "- Finish" in prefixes[-1]
    assert not any(label in prefixes[-1] for label in ("private label", "roadmap", "1. Start"))
    assert prefixes[-1].endswith("7")


def test_formatting_and_config():
    assert "x²" in safe_markdown("$x^2$")
    assert "<img" not in safe_markdown("<img src=x>")
    assert "http" not in safe_markdown("![alt](https://example.invalid)")
    plan = StudySessionConfig("Sam", "12", "Science", "Gravity", objectives="Read a graph")
    assert plan.objectives == "Read a graph"


@pytest.mark.asyncio
async def test_provider_preview_precedes_end():
    teacher = Ollama("qwen3:1.7b")
    seen = []

    async def stream(messages, schema):
        yield '{"title":"Par'
        assert seen[-1] == ("Draft", "# Par")
        yield 'abola"}'

    teacher.stream = stream
    token = live_notes.set(lambda *event: seen.append(event))
    try:
        assert json.loads(await teacher.answer([], {"type": "object"}))["title"] == "Parabola"
    finally:
        live_notes.reset(token)
    assert seen[-1] == ("Draft", "# Parabola")
