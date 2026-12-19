import pytest

from app.cognition.notebook import Notebook, review_notebook
from app.cognition.study_intent import ConversationWindow, learning_goal, lesson_action


@pytest.mark.parametrize("request_text", [
    "I want to learn AI.", "Mujhe AI seekhna hai.", "I want to study artificial intelligence.",
    "AI bilkul basic se samjhao.", "Teach me artificial intelligence.", "AI ka complete course start karo.",
    "Explain artificial intelligence from zero.", "I have never studied AI before.",
    "Mujhe artificial intelligence basic se seekhna hai, mujhe iske baare mein kuch nahi pata.",
    "Could you teach me A.I.?", "मुझे एआई सीखना है",
])
def test_learning_subject(request_text):
    goal = learning_goal(request_text)
    assert (goal.subject, goal.operation) == ("Artificial Intelligence", "LEARN_SUBJECT")


def test_goals_generalize_and_do_not_intercept_questions():
    assert learning_goal("Mujhe machine learning padhni hai.").subject == "machine learning"
    assert learning_goal("Start teaching me Python.").subject == "Python"
    assert learning_goal("Please help me study volcanic rocks").subject == "volcanic rocks"
    assert learning_goal("Mujhe AI ke detailed notes chahiye.").operation == "GENERATE_NOTES"
    for text in ("What is AI?", "Verify this AI claim", "I don't want to study AI", "Is AI hard to learn?"):
        assert learning_goal(text) is None
    session = ConversationWindow()
    assert session.resolve("I want to learn") is None
    assert learning_goal(session.resolve("acoustics")).subject == "acoustics"
    assert session.resolve("What is sound?") == "What is sound?"
    assert session.clarify_spoken_goal("mujhe ... sikna hai, samjhe?")
    assert learning_goal(session.resolve("linear algebra")).subject == "linear algebra"
    assert not session.clarify_spoken_goal("Mujhe algebra nahi seekhna hai")
    assert lesson_action("Wait, pehle ek example do.") == "example"
    assert lesson_action("Ab wapas wahi se start karo.") == "resume"
    assert lesson_action("Actually mujhe ye wala part samajh nahi aaya.") == "simplify"


def test_notebook_corrects_observed_contradiction():
    line = "Python is interpreted, not compiled."
    notebook = Notebook(title="Python", clarification="", flow=[line],
                        notes=[dict(line=line, explanation="Executed line by line", check="How?")])
    review_notebook(notebook, "Python", "English")
    assert "bytecode" in notebook.notes[0].line == notebook.flow[0]
