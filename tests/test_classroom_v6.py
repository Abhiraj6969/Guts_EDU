import pytest
from unittest.mock import AsyncMock
from app.cognition.classroom_v6 import Session, generate, ambiguous
from app.education.calculus_v6 import explain_limit
from app.verification.education import check_reasoning, unnumber


def test_ambiguity():
    assert Session("Sam", "12", "Math", "derivatives.").outline()[0][0] == "Limits"
    assert ambiguous("Class 12 maths derivation")
    assert not ambiguous("derivation in formal logic")
    with pytest.raises(ValueError, match="calculus"):
        Session("Sam", "12", "Math", "Derivation").outline()
    assert unnumber("1. 1. Introduction") == "Introduction"
    assert unnumber("3.14 radians") == "3.14 radians"


def test_reasoning():
    for claim in (
        "Using disjunction elimination, derive 'P ∨ Q' from P.",
        "Proof of the Pythagorean theorem. By the Pythagorean theorem we obtain the result.",
        "An Ethernet hub learns MAC addresses.",
        "By conjunction elimination we infer A and B from A.",
        "Prove that u² + v² = w². Assume u^2+v^2=w^2.",
    ):
        with pytest.raises(ValueError):
            check_reasoning(claim)
    check_reasoning("By disjunction introduction we derive X or Y from X.")
    assert "indeterminate" in explain_limit("Can I evaluate 0/0?", "English")
    assert not explain_limit("How is a slope defined?", "Hinglish")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "subject,topic,n",
    [("Math", "Differentiation", 9), ("Formal logic", "Disjunction", 1), ("Maths", "Mathematical proofs", 1)],
)
async def test_checked_modules(subject, topic, n):
    teacher = AsyncMock()
    session = Session("A", "12", subject, topic, minutes=15)
    pages, later = await generate(session, teacher, lambda *_: None)
    assert len(pages) == n
    assert all(p.definition and p.question and p.speech != p.alternate for p in pages)
    if n == 9:
        assert later and len(set(p.example for p in pages)) == 9
        assert "8/9" in pages[5].example
    teacher.chapter_notes.assert_not_called()


def test_mode_allocation():
    session = Session("A", "Beginner", "Math", "Calculus", "Limits\nSeries\nSums", minutes=15)
    assert len(session.outline()[0]) == 1
    session.mode = "Overview"
    assert len(session.outline()[0]) == 3
    session.mode = "Custom"
    with pytest.raises(ValueError):
        session.outline()
