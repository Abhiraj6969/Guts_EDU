from dataclasses import replace

import pytest

from app.cognition.router import DynamicCognitiveRouter
from app.education.worked import FORMULAS
from app.verification.quantities import check_claim


@pytest.mark.parametrize("question,valid", [
    ("Is 2 + 3 = 5 correct?", True),
    ("Is 12 g / 3 mL = 9 g/mL correct?", False),
    ("1 kg ÷ 500 mL = 2000 kg/m³", True),
    ("8 g / 2 cm³ = 4 g", False),
    ("1 kg + 100 g = 1.1 kg", True),
    ("0.1 + 0.2 = 0.3", True),
    ("1 g - 3 L = 2 L", False),
    ("4 g / 0 mL = 1 g/mL", False),
    ("6 * 3 = 4", False),
    ("7 furlongs + 2 furlongs = 9 furlongs", None),
])
def test_exact_checks(question, valid):
    check = check_claim(question)
    assert check.valid is valid
    assert DynamicCognitiveRouter().route(question).reply == check.explanation


def test_symbolic_and_open_ended_questions_fall_through():
    for question in ("2x+1=5", "Explain why 2+2=4", "3+2=5 and 1+2=3"):
        assert check_claim(question) is None


def test_structured_examples_and_mutations():
    for formula in FORMULAS.values():
        for index in range(28):
            assert "couldn't verify" not in formula.render(index, "English")
        invalid = replace(formula, units=("", "", " kg"))
        assert "couldn't verify" in invalid.render(1, "English")
