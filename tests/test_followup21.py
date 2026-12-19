from types import SimpleNamespace
import ast

import pytest

from app.cognition.notebook import Notebook, review_notebook
from app.providers.desktop import LocalTeacher
from app.verification.examples import repair_output


def test_annotation_scope():
    code = "~~~python\ndef display(x):\n    print(x)\nv = display(12)\nprint(v) # Output: 12\n~~~".replace("~~~", chr(96)*3)
    assert "Output: None" in repair_output(code)
    for line in ["return x", "yield x", "return 12"]:
        modified = code.replace("print(x)", line)
        assert repair_output(modified) == modified


def test_packed_example():
    def validate(code):
        draft = Notebook(title="Python",clarification="",notes=[],flow=[],worked_example=code)
        review_notebook(draft,"Python","English")
        return ast.parse(draft.worked_example)
    tree = validate("def cube(n): return n ** 3 print(cube(4))")
    assert len(tree.body) == 2
    with pytest.raises(ValueError):
        validate("def cube(n): return n ** 3 print(other(4))")


@pytest.mark.asyncio
async def test_contextual_example_and_topic_change():
    teacher = LocalTeacher("qwen3:1.7b")
    turns = []
    async def stream(messages):
        turns.append(messages)
        yield "Separate tables cannot have the same primary key." if len(turns)==1 else "A new topic."
    teacher.provider = SimpleNamespace(stream=stream,latency={"total_s":12})
    shown, spoken = [], []
    teacher.on_partial, teacher.on_sentence = shown.append, spoken.append
    first = await teacher.ask_text("SQL workshop", "Explain uniqueness of keys across tables")
    second = await teacher.ask_text("SQL workshop", "Please share a simpler example.")
    assert "Students" in first and "product" in second
    assert len(turns)==1 and shown==spoken==[first,second]
    assert teacher.provider.latency=={"reason":"reviewed_example","model":None}
    assert await teacher.ask_text("Botany", "Why?")=="A new topic."


@pytest.mark.asyncio
async def test_compact_lesson_while_indexing_and_grounded_followup():
    import asyncio
    from unittest.mock import AsyncMock, Mock
    from core.ai_manager import AIManager
    from storage.learning_profile import StudentProfile
    from app.providers.manager import ModelManager
    from app.verification.principles import guidance, review_answer

    question = "Explain primary key uniqueness across tables."
    corrected = review_answer(guidance("SQL",question),"Two tables cannot share a primary key.")
    provider = SimpleNamespace(ask_text=AsyncMock(return_value=corrected))
    manager = ModelManager("qwen3:1.7b", 10)
    search = SimpleNamespace(manager=manager,compact_lesson=Mock(return_value="[1] SQL"))
    tutor = AIManager(SimpleNamespace(text_provider="ollama"),provider,None,
                      Mock(get_weak_topics=Mock(return_value=[])),
                      Mock(build_memory_context=Mock(return_value="")),retrieval=search)
    tutor.lesson_topic = "SQL"
    tutor.lesson_material_id = 2
    profile = StudentProfile()
    profile.language = "English"
    async with manager.admit("embedding", 1):
        passages, answer = await asyncio.wait_for(tutor.text(profile,question,"SQL"), 1)
        assert passages == "[1] SQL" and answer == corrected
        assert "product" in (await tutor.text(profile,"Show another example","SQL"))[1]
    search.compact_lesson.assert_called_once_with(2)
    provider.ask_text.assert_awaited_once()
