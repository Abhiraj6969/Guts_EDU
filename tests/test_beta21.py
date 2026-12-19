"""Acceptance regressions for the shared educational path. No external calls."""
import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.cognition.classroom_tools import parse_call
from app.cognition.study_intent import learning_goal
from app.cognition.notebook import Notebook, check_draft
from app.education.text_locale import reference_terms
from app.voice.local import topic_supported, academic_spelling
from app.verification.principles import guidance, review_answer


@pytest.mark.parametrize("request_text,expected", [
    ("मैं खगोल विज्ञान सीखना चाहती हूँ।","खगोल विज्ञान"),
    ("मुझे इतिहास शुरू से सीखना है।","इतिहास"),
    ("मुझे गणित नहीं पढ़ना है।",None),
    ("I'm new to marine biology.", "marine biology"),
    ("Walk me through the basics of combinatorics.", "combinatorics"),
    ("संगीत के नोट्स बनाओ।","संगीत"),
    ("मुझे आई सीखना है।",None),
])
def test_general_goals(request_text,expected):
    goal=learning_goal(request_text)
    assert (goal.subject if goal else None)==expected


@pytest.mark.parametrize("text,action,argument",[
    ("कृपया पढ़ाई जारी रखो।","resume",""),
    ("Ab wapas padhaana start karo.","resume",""),
    ("थोड़ा रुको।","pause",""),
    ("Calculate 39 plus 81.","calculate","39+81"),
    ("Ab geometry par chalo.","switch","geometry"),
    ("अंग्रेजी में समझाओ।","language","English"),
    ("Zara ruk jao.","pause",""),
    ("Thodi der rukko", "pause", ""),
    ("Please ab phir se padhai shuru kar do", "resume", ""),
    ("Hindi main samjhaao", "language", "Hindi"),
    ("Ek aur example samjhao", "example", ""),
])
def test_control_variants(text, action, argument):
    call=parse_call(text,lesson=True)
    assert (call.name,call.argument)==(action,argument)


def test_recognition_and_context():
    assert topic_supported("mechanics","Much mechanic basic padney high")
    assert not topic_supported("AI","Mujhe I seekhna hai")
    assert not topic_supported("Python","Much Java padney high")
    assert academic_spelling("optiks",())=="optics"
    assert "previous example" in reference_terms("pichla example samjhao")
    assert "where is this" in reference_terms("ye mere notes mein kahan hai")


def test_distance_calculation():
    item=dict(line="Motion",explanation="Speed",check="How far?")
    book=Notebook(title="Motion",clarification="",flow=[],notes=[item,item],roadmap=["Speed"],
                  prerequisites="Division",objective="Estimate speed",common_mistake="Ignoring units",
                  worked_example="A dog travels 60 meters in 5 seconds. Find average velocity.",
                  example_result="12 m/s")
    check_draft(book)
    assert "average speed" in book.worked_example
    book.example_result="4 m/s"
    with pytest.raises(ValueError):
        check_draft(book)


def test_unsupported_claims_are_scoped():
    statement="Objects are passed by reference."
    assert review_answer(guidance("Java","Explain argument passing for objects"),statement)!=statement
    assert review_answer(guidance("Unrelated topic","Compare verbs"),statement)==statement


@pytest.mark.asyncio
async def test_interruption_and_disconnect_simulated():
    from core.gemini_live import GeminiTeacherClient, HAS_GENAI
    if not HAS_GENAI:
        pytest.skip("Optional SDK")
    teacher=GeminiTeacherClient("")
    teacher.education_only=True
    heard=[]
    teacher.on_text_chunk=heard.append
    teacher.on_user_transcript=heard.append
    teacher.on_interrupted=Mock()
    teacher.on_status=Mock()
    attempts=[]
    class Transport:
        turns=0

        async def receive(self):
            self.turns+=1
            if self.turns>2:
                raise ConnectionError("disconnected")
            interrupted=self.turns==1
            value="cancelled" if interrupted else "clean"
            yield SimpleNamespace(server_content=SimpleNamespace(
                interrupted=interrupted, turn_complete=not interrupted,
                input_transcription=SimpleNamespace(text=value),output_transcription=SimpleNamespace(text=value)))

    @asynccontextmanager
    async def connect(**kwargs):
        attempts.append(kwargs["model"])
        yield Transport()

    teacher._client=SimpleNamespace(aio=SimpleNamespace(live=SimpleNamespace(connect=connect)))
    await asyncio.wait_for(teacher._run_live_loop("education","Female"),3)
    assert heard==["clean","clean"]
    teacher.on_interrupted.assert_called_once()
    assert attempts==[teacher.live_model] and not teacher.is_live_connected


@pytest.mark.asyncio
async def test_late_teaching_task_has_no_side_effect():
    from core.orchestrator import GutsOrchestrator
    session=SimpleNamespace(_session_ended=False,lesson_turn=10)
    await GutsOrchestrator._teach_current_line(session,9)
