import base64
from xml.etree import ElementTree as ET

import pytest

from app.cognition.classroom_v6 import Page
from app.education.visual_notes import Visual, choose, diagram, document
from app.voice.teaching import TurnBuffer, plan


def page(title="Pattern", flow=""):
    return Page(
        title,
        "<script>alert(1)</script>",
        "Cause\nEffect",
        "Observe",
        "Avoid",
        "What changes?",
        "",
        "",
        "Generated",
        flow=flow,
    )


@pytest.mark.parametrize(
    "title,kind",
    [
        ("CIA triad", "map"),
        ("Security patch", "compare"),
        ("Neural networks", "process"),
        ("Definition of Netizen", "process"),
    ],
)
def test_visual_selection(title, kind):
    p = page(title)
    v = choose(p)
    assert v.kind == kind
    for slide in [True, False]:
        html = document(p, "Detailed", slide)
        assert v.caption in html and "<script>" not in html


def test_general_flow():
    p = page(flow="Observe ice → Measure displacement → Compare speed")
    v = choose(p)
    assert v.labels[-1] == "Compare speed"
    svg = ET.fromstring(base64.b64decode(diagram(v).split(",")[1]))
    assert "Observe ice" in "".join(svg.itertext())
    assert choose(page()) is None
    assert choose(page(flow="1820 fieldwork → 1900 publication")).kind == "timeline"
    with pytest.raises(ValueError):
        Visual("process", "", ("a", "a"))


def test_voice_context():
    utterance = plan("Network mein packets kaise transfer hote hain?")
    assert utterance.hindi and "में" in utterance.text and "packets" in utterance.text
    assert "एक्स स्क्वेयर" in plan("Agar x² = 9, toh kya hoga?").text
    assert not plan("A neural network is a model.").hindi
    assert "https://host/aur" in plan("Kya https://host/aur hai?").text
    assert "print(aur)" in plan("Kya print(aur) hai?").text
    assert plan("3 × 2 = 6").pace < 1


def test_fragment_lifetime():
    buf = TurnBuffer()
    assert not buf.submit("what is", 0, 1)
    assert buf.submit("velocity", 0, 2) == "what is velocity"
    assert not buf.submit("how does", 0, 3)
    assert buf.submit("motion", 1, 4) == "motion"
    assert not buf.submit("what is", 1, 5)
    assert buf.submit("a patch", 1, 13) == "a patch"


def test_volume_conversion_observed_in_glaciology():
    from app.verification.education import check_reasoning

    with pytest.raises(ValueError, match="Volume conversion"):
        check_reasoning("-0.5 × 10^12 m³ = -500,000 km³")
    check_reasoning("-0.5 × 10^12 m³ = -500 km³")


def test_motion_plot_and_formula():
    from app.education.visual_notes import clean

    p = page("Uniform motion")
    svg = base64.b64decode(diagram(choose(p)).split(",")[1])
    assert b"420,33" in svg and b"Distance (m)" in svg
    assert clean(r"$x^2 = 3 \times 3$") == "x² = 3 × 3"
    p.section_start = False
    assert choose(p) is None


def test_second_slide_explanation_after_resuming():
    from types import SimpleNamespace

    from app.voice.teaching import mixed_reply
    from ui.classroom_v6 import Classroom

    p = page("Definition of Netizen · 2/4")
    p.definition = "Netizens are responsible for maintaining cybersecurity and protecting digital assets."
    p.section_start = False
    said = []
    room = SimpleNamespace(
        pages=[page(), p],
        index=1,
        plan=SimpleNamespace(teaching="Hinglish"),
        say=lambda text, done: said.append(text),
        wait=lambda: None,
    )
    Classroom.explain(room)
    assert mixed_reply(said[0]) and "phone numbers" in said[0]


@pytest.mark.asyncio
async def test_english_fallback_visible_without_voicing_english_as_hinglish():
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from app.cognition.classroom_v6 import Session
    from app.voice.teaching import mixed_reply
    from ui.classroom_v6 import Classroom

    plan = Session("Demo", "University", "Earth science", "Glaciology", teaching="Hinglish")
    said, shown = [], []
    ai = SimpleNamespace(ask_text=AsyncMock(return_value="Ice moves under its own weight."))
    room = SimpleNamespace(
        pages=[page()],
        index=0,
        plan=plan,
        epoch=1,
        engine=SimpleNamespace(ai=ai),
        say=lambda text, done: said.append(text),
        wait=lambda: None,
        log=SimpleNamespace(append=shown.append),
    )
    Classroom.ask(room, "Why does it move?")
    await room.work
    assert "Ice moves" in shown[0] and mixed_reply(said[0])
    assert ai.ask_text.await_count == 1
