"""Syllabus ingestion, coverage and curriculum boundaries."""

from dataclasses import asdict

import pytest

from app.cognition import syllabus
from app.cognition.classroom_v6 import Session, generate


def test_university_relationships():
    raw = (
        "Module I: Dynamics\n1.1 Forces\n1.1.1 Friction\n1.2 Energy\n"
        "Module II: Waves\n•  Energy\n   ◦ Frequency\n   ◦ FREQUENCY."
    )
    units = syllabus.parse_syllabus(raw)
    assert [t["title"] for t in units] == [
        "Module I: Dynamics",
        "Forces",
        "Friction",
        "Energy",
        "Module II: Waves",
        "Energy",
        "Frequency",
    ]
    assert units[2]["parents"] == ["Module I: Dynamics", "Forces"]
    assert units[-1]["parents"] == ["Module II: Waves", "Energy"]
    assert units[-1]["occurrences"] == 2


def test_chapter_numbers_and_measurements():
    units = syllabus.parse_syllabus("Chapter 1\n1.1 Pressure\n1.0 x 10^5 Pa\n3.14 radians")
    assert [x["title"] for x in units] == ["Pressure", "1.0 x 10^5 Pa", "3.14 radians"]
    assert all(x["parents"] == ["Chapter 1"] for x in units)


def test_numbered_modules_keep_their_markers_out_of_lessons():
    units = syllabus.parse_syllabus(
        "1. Module I: Linear motion\n1.1 Velocity\n1.2 Acceleration\n2. Module II: Circular motion"
    )
    assert [u["title"] for u in units] == [
        "Module I: Linear motion",
        "Velocity",
        "Acceleration",
        "Module II: Circular motion",
    ]
    assert units[1]["parents"] == units[2]["parents"] == ["Module I: Linear motion"]


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("फ़ंक्शन, सीमा; अवकलन।", ["फ़ंक्शन", "सीमा", "अवकलन"]),
        (
            "Pehle nodes samjho, phir edges; फिर graphs पढ़ो।",
            ["Pehle nodes samjho", "phir edges", "फिर graphs पढ़ो"],
        ),
        ("1. Light 2. Hea-\nt 3. Sound", ["Light", "Heat", "Sound"]),
        ("Page 2 of 3\n•Cells●Tissues◦ Organs", ["Cells", "Tissues", "Organs"]),
        ("--- Page 1 ---\nLimits\n--- Page 2 ---\nDerivatives", ["Limits", "Derivatives"]),
        (
            'Numbers (x, y), "profit, loss", budgets of 1,000',
            ["Numbers (x, y)", '"profit, loss"', "budgets of 1,000"],
        ),
        ("A:\n• First\nB:\n• Second", ["A", "First", "B", "Second"]),
        ("Unit I: Algebra Unit II: Geometry", ["Unit I: Algebra", "Unit II: Geometry"]),
    ],
)
def test_formats(raw, expected):
    assert [u["title"] for u in syllabus.parse_syllabus(raw)] == expected


def test_prose_preserves_all_words_and_raw():
    paragraph = " ".join(f"word{i}" for i in range(700))
    plan = Session("Example", "University", "English", "Literature", paragraph)
    active, later = plan.outline()
    assert later and " ".join(active + later) == paragraph
    assert max(map(len, active + later)) <= 155
    assert plan.syllabus == paragraph
    restored = Session(**asdict(plan))
    assert restored.outline() == (active, later)


def test_large_and_duplicate_coverage():
    labels = [f"Topic {i}" for i in range(1001)]
    plan = Session("Student", "School", "Geography", "Regions", ", ".join(labels + ["topic 0"]))
    active, later = plan.outline()
    assert active + later == labels
    assert plan.structured_syllabus[0]["occurrences"] == 2
    plan.session_number = 2
    second, rest = plan.outline()
    assert second + rest == later


def test_parser_recovery(monkeypatch):
    def broken(raw):
        raise ValueError("broken")

    monkeypatch.setattr(syllabus, "structured", broken)
    assert syllabus.parse_syllabus("recover this material")[0]["title"] == "recover this material"
    with pytest.raises(ValueError, match="No readable words"):
        syllabus.parse_syllabus(";;;***")


@pytest.mark.asyncio
async def test_model_error_is_not_a_format_error(monkeypatch):
    async def offline(*args, **kw):
        raise RuntimeError("Offline test")

    monkeypatch.setattr("app.cognition.classroom_v6.prepare_lesson", offline)
    with pytest.raises(RuntimeError, match="Offline test"):
        await generate(Session("A", "Class 10", "Science", "Soil", "Soil, minerals"), None, lambda *_: None)


@pytest.mark.asyncio
async def test_topic_only_roadmap():
    plan = Session("A", "Class 10", "Python", "Python")
    from app.cognition.notebook import python_starter

    class Teacher:
        async def chapter_notes(self, *args):
            return python_starter()

    pages, later = await generate(plan, Teacher(), lambda *_: None)
    assert pages and not later
    assert len(plan.structured_syllabus[0]["roadmap"]) >= 4
