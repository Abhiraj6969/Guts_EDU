"""Choose teaching style from explicit student requests and observed practice."""

import re


def teaching_instruction(question, skills):
    q = question.casefold()
    if re.search(r"confus|don't understand|simpler|samajh|समझ", q):
        return "Change strategy: use an everyday analogy, then one short worked example and a check for understanding."
    if re.search(r"socratic|hint|guide me", q):
        return "Ask one guiding question. Let the learner attempt the next step."
    if re.search(r"test me|practice|quiz", q):
        return (
            "Give one retrieval-practice question. Wait for the student's answer before giving the solution."
        )
    if re.search(r"why|compare|क्यों|kyun", q):
        return "Use a comparison or causal explanation, then invite the student to apply the idea."
    if skills and skills["estimate"] < 0.6:
        return (
            "Use a short worked example before independent practice. Recent practice skill: "
            + skills["skill"]
        )
    return "Answer directly. Match the student's language and requested depth."
