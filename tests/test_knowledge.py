from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from app.education.knowledge import INDEX, definitions, identify
from core.ai_manager import AIManager


def test_knowledge_links_and_languages():
    for (topic, skill), item in INDEX.items():
        assert item.identifier in item.source and item.status == "project-reviewed"
        assert all((topic, other) in INDEX for other in item.related)
        for language in item.languages:
            assert definitions(topic, [skill], language)
        assert definitions(topic, [skill], "unknown") is None
    assert identify("neural-networks", "How is the weighted sum computed?") == ["weighted-sum"]
    assert identify("density", "define weight") == []
    assert identify("dns", "what is mDNS?") == []


@pytest.mark.asyncio
@pytest.mark.parametrize("topic,query,key", [
    ("dns", "What is DNS?", "dns"),
    ("loops", "Describe a loop", "loop"),
    ("fractions", "Define the denominator", "denominator"),
    ("density", "Explain density", "density"),
    ("neural-networks", "Explain the weighted sum", "weighted-sum"),
])
async def test_cross_subject_dispatch(topic, query, key):
    teacher = SimpleNamespace(ask_text=AsyncMock(return_value="General explanation"))
    tutor = AIManager(SimpleNamespace(text_provider="ollama"), teacher, None, None, None)
    tutor.lesson_topic = topic
    tutor._context = Mock(return_value=("", "Teach.", {}))
    profile = SimpleNamespace(language="English")
    _, reply = await tutor.text(profile, query, "")
    assert reply == INDEX[topic, key].concept.definition
    assert tutor.dialogue.subject == INDEX[topic, key].subject
    teacher.ask_text.assert_not_called()
    await tutor.text(profile, "Explain how a violin produces sound", "")
    teacher.ask_text.assert_awaited_once()
