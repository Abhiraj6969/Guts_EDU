import asyncio

import httpx
import pytest

from app.core.controller import Controller
from app.core.resources import PrioritySlot
from app.providers.desktop import LocalTeacher
from app.resilience.errors import classify
from app.verification.math import calculate


def test_reference_math():
    for prompt, gold in [
        ("determinant [[1,2],[3,4]]", "-2"),
        ("dot [[1,2],[3,4]]", "11"),
        ("cross [[1,0,0],[0,1,0]]", "[0, 0, 1]"),
        ("differentiate x^2", "2*x"),
        ("integrate x", "x**2/2 + C"),
        ("limit x^2 as x -> 2", "4"),
        ("probability [2,6]", "1/3"),
    ]:
        assert calculate(prompt) == gold


def test_sentences_and_followup():
    async def run():
        teacher = LocalTeacher("qwen3:1.7b")
        captured = []

        async def stream(messages):
            captured.append(messages)
            for piece in ("जल", " ठंडा है। ", "Ice floats."):
                yield piece

        teacher.provider.stream = stream
        spoken = []
        teacher.on_sentence = spoken.append
        await teacher.ask_text("Tutor", "Explain ice in Hindi.")
        await teacher.ask_text("Tutor", "Why does it float?")
        assert spoken[:2] == ["जल ठंडा है।", "Ice floats."]
        assert captured[1][1]["content"] == "Explain ice in Hindi."
        assert captured[1][2]["role"] == "assistant"

    asyncio.run(run())


def test_cancel_priority_and_recovery():
    async def run():
        slot = PrioritySlot()
        order = []

        async def use(priority, name):
            async with slot.use(priority):
                order.append(name)

        async with slot.use(0):
            jobs = [
                asyncio.create_task(use(i, name))
                for i, name in [(2, "background"), (0, "voice"), (1, "obsolete")]
            ]
            await asyncio.sleep(0)
            jobs[-1].cancel()
        await asyncio.gather(*jobs, return_exceptions=True)
        assert order == ["voice", "background"]
        assert not slot.active

    asyncio.run(run())
    event = classify(
        httpx.Response(429, json={"error": {"details": [{"violations": [{"quotaId": "RequestsPerDay"}]}]}})
    )
    assert event.daily
    with pytest.raises(ValueError):
        Controller(lambda _: None).move("SPEAKING")
