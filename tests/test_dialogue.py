import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from benchmarks.lesson_followups import REPLAY
from core.ai_manager import AIManager


def setup_tutor():
    teacher = SimpleNamespace(ask_text=AsyncMock(return_value="Try 8 times 0.5 to get 4."))
    tutor = AIManager(SimpleNamespace(text_provider="ollama"), teacher, Mock(), None, None)
    tutor.lesson_topic = "neural-networks"
    tutor.lesson_material_id = 21
    tutor.search.find.return_value = "[1] Chapter / page 5\nWeights multiply inputs."
    tutor._context = Mock(return_value=("", "Teach.", {}))
    return tutor, SimpleNamespace(language="English")


@pytest.mark.asyncio
async def test_long_replay_reference_routing():
    tutor, profile = setup_tutor()
    for i, question in enumerate(REPLAY, 1):
        _, reply = await tutor.text(profile, question, "")
        prompt, raw = tutor.gemini.ask_text.call_args.args
        if i == 7:
            assert "3 represents the weight" in reply
        if i in (8, 9):
            assert ("भार" if i == 8 else "weight hai") in reply
        if i in (10, 11):
            assert "page 5" in reply and tutor.dialogue.page == 5
            tutor.search.find.assert_called_with("weights", material_id=21, ranked=True)
        if i == 13:
            assert REPLAY[11] in reply
        if i == 14:
            assert "no recorded" in reply
        if i in (18, 19):
            assert "computer networking" in raw and "neural" not in raw
            assert tutor.dialogue.page is None
        if i == 20:
            assert tutor.dialogue.topic == "neural-networks"
            assert tutor.dialogue.question == REPLAY[15]
    assert profile.language == "English"


@pytest.mark.asyncio
async def test_cross_subject_reference_reset_and_ambiguity():
    tutor, profile = setup_tutor()
    tutor.lesson_topic = "geometry"
    await tutor.text(profile, "Illustrate the area of a triangle", "")
    await tutor.text(profile, "Could you clarify the second value?", "")
    assert json.loads(tutor.gemini.ask_text.call_args.args[1])["reference"]["selected_value"] == "0.5"
    assert "Which" in (await tutor.text(profile, "Describe the fourth figure", ""))[1]
    await tutor.text(profile, "Move to optics", "")
    assert "Which" in (await tutor.text(profile, "Why?", "stale lesson line"))[1]
    tutor.reset_dialogue()
    assert not tutor.previous_topic and not tutor.dialogue.answer
    assert "Which" in (await tutor.text(profile, "Elaborate", ""))[1]


@pytest.mark.asyncio
async def test_failed_generation_keeps_prior_context():
    tutor, profile = setup_tutor()
    await tutor.text(profile, "Describe weights", "")
    tutor.gemini.ask_text.side_effect = ValueError("bad response")
    with pytest.raises(ValueError):
        await tutor.text(profile, "Explain bias in Hindi", "")
    assert tutor.dialogue.skill == "weights" and not tutor.dialogue.language


@pytest.mark.asyncio
async def test_desktop_deep_route_and_required_context():
    tutor, profile = setup_tutor()
    await tutor.text(profile, "Check `8*7` and `13+6` before comparing their values", "")
    context = json.loads(tutor.gemini.ask_text.call_args.args[1])
    assert context["checked_calculations"] == {"8*7": "56", "13+6": "19"}
    tutor._context.return_value = ("", None, {})
    with pytest.raises(RuntimeError, match="Required desktop"):
        await tutor.text(profile, "Distinguish evaporation from condensation", "")
    assert tutor.gemini.ask_text.await_count == 1


@pytest.mark.asyncio
async def test_density_example_carries_units_and_changes():
    tutor, profile = setup_tutor()
    tutor.lesson_topic = "density"
    await tutor.text(profile, "How do we measure density?", "")
    first = (await tutor.text(profile, "One more worked example", ""))[1]
    assert "18 g ÷ 3 mL = 6 g/mL" in first
    assert "3 mL represents the volume" in (await tutor.text(profile, "Describe the second value", ""))[1]
    assert "आयतन" in (await tutor.text(profile, "Switch to Hindi", ""))[1]
    assert first != (await tutor.text(profile, "Show a different example", ""))[1]


def test_route_transfer():
    from app.cognition.router import DynamicCognitiveRouter
    route = DynamicCognitiveRouter().route
    assert route("Draft a worksheet for fractions").path() == "deep"
    assert route("Look across the passages for contradictions").path() == "deep"
    assert route("What makes a good lesson?").path() == "smart"
    assert route("What is the meaning of a file?").path() == "smart"
    assert route("Differentiate x^3").math
    assert route("Describe a histogram").path() == "smart"


@pytest.mark.asyncio
async def test_language_transfer_across_unfamiliar_phrasing():
    tutor, profile = setup_tutor()
    await tutor.text(profile, "Define weight", "")
    await tutor.text(profile, "Ek aur numerical batao", "")
    assert "6 input hai" in (await tutor.text(profile, "Pehla ank kya hai?", ""))[1]
    assert "3 भार" in (await tutor.text(profile, "दूसरा अंक क्या है?", ""))[1]
    assert "18 weighted contribution" in (await tutor.text(profile, "Teesra number kya hai?", ""))[1]
    await tutor.text(profile, "Previous answer Hindi mein explain karo", "")
    assert tutor.dialogue.language == "Hindi"
    assert profile.language == "English"
    teacher = tutor.gemini.ask_text
    teacher.assert_not_awaited()
    await tutor.text(profile, "Explain how a railway junction works", "")
    teacher.assert_awaited_once()
