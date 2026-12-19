from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from app.education.lesson_context import ClassificationExample, EXAMPLE, lesson_guidance
from app.education.verified_lessons import NN
from core.ai_manager import AIManager


def test_held_out_example_must_be_new_and_in_scope():
    assert "dog" in EXAMPLE.explain()
    for label, identifier in (("star", "new"), ("square", "seen")):
        with pytest.raises(ValueError):
            ClassificationExample(("circle", "square"), label, ("seen",), identifier).explain()
    for concept in NN.concepts:
        assert concept.definition in lesson_guidance(concept.skill)


@pytest.mark.asyncio
async def test_lesson_followup_and_topic_change():
    teacher = SimpleNamespace(ask_text=AsyncMock(return_value="A response."))
    tutor = AIManager(SimpleNamespace(text_provider="ollama"), teacher, None, None, None)
    tutor.lesson_topic = NN.topic
    tutor._context = Mock(return_value=("", "Teach.", {}))
    profile = SimpleNamespace(language="English")
    _, correction = await tutor.text(profile, "Can a bias repair an absent feature?", "")
    assert "cannot reconstruct" in correction
    _, example = await tutor.text(profile, "Give another example.", "")
    assert "12" in example and "10" in example
    teacher.ask_text.assert_not_called()
    await tutor.text(profile, "Why?", "")
    prompt, question = teacher.ask_text.call_args.args
    assert "trainable additive offset" in question and "Missing features" in prompt
    await tutor.text(profile, "Explain test data in two sentences.", "")
    assert "new picture labeled dog" in teacher.ask_text.call_args.args[0]
    await tutor.text(profile, "Explain volcanoes.", "")
    assert "trainable additive offset" not in teacher.ask_text.call_args.args[0]
    assert "Which part" in (await tutor.text(profile, "Explain this.", ""))[1]
    for question, detail in (
        ("Can bias fix missing data?", "cannot reconstruct"),
        ("Does every update improve the next prediction?", "worse"),
        ("Give a training and testing example for classifying circles and squares", "kept out"),
    ):
        _, short = await tutor.text(profile, question + " in one sentence.", "")
        assert detail in short and short.count(".") == 1
