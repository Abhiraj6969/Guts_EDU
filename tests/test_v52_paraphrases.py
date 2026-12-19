"""Safety checks for compositional grading, including sign, negation and scope."""

import pytest
from app.education.assessment import QuestionAwareAssessmentEngine
from app.education.verified_lessons import SPECS


@pytest.mark.parametrize(
    "skill,answer,full_credit",
    [
        ("inputs", "the height of a tree in meters", True),
        ("inputs", "the predicted height of a tree in meters", False),
        ("weights", "a weight multiplies a feature value", True),
        ("weights", "a weight never multiplies the input", False),
        ("testing", "the parameters remain frozen", True),
        ("testing", "the parameters remain frozen unless we get the wrong label", False),
        ("density", "divide the sample's mass by its volume", True),
        ("density", "divide the sample's volume by its mass", False),
        ("density", "divide its mass by the space it occupies", True),
        ("density", "divide its mass by the space it occupies plus the container volume", False),
        ("weighted-sum", "(2 * 3) + 1 = 7", True),
        ("weighted-sum", "2 + 5 = 7", False),
        ("weighted-sum", "3 * 2 + 1 = -7", False),
        ("weighted-sum", "3 * 2 - 1 = 7", False),
        ("loop", "it repeats the loop body for each element", True),
        ("loop", "it repeats the loop body for each element except the last one", False),
        ("dns", "a password and an IP address", False),
        ("training", "not training examples", False),
    ],
)
def test_semantic_boundaries(skill, answer, full_credit):
    spec = next(s for s in SPECS if any(c.skill == skill for c in s.concepts))
    q = next(c.question for c in spec.concepts if c.skill == skill)
    result = QuestionAwareAssessmentEngine(spec, "boundary").assess(q, answer)
    assert (result.classification == "CORRECT") == full_credit


@pytest.mark.parametrize("skill,answer,expected", [
    ("inputs", "predicted output from the same forward pass", "INCORRECT"),
    ("inputs", "predicted output from the previous forward pass", "NEEDS_CLARIFICATION"),
    ("generalization", "memorizing the training labels only", "INCORRECT"),
    ("generalization", "not memorizing the training labels only", "NEEDS_CLARIFICATION"),
])
def test_concept_error_scope(skill, answer, expected):
    spec = next(s for s in SPECS if any(c.skill == skill for c in s.concepts))
    question = next(c.question for c in spec.concepts if c.skill == skill)
    assert QuestionAwareAssessmentEngine(spec, "scope").assess(question, answer).classification == expected
