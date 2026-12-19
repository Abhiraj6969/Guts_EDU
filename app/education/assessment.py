"""Question-specific evidence and conservative scoring for reviewed lesson objectives."""

import re
from decimal import Decimal
from enum import StrEnum
from pydantic import BaseModel, Field
from app.education.verified_lessons import Concept, SharedLessonSpecification
from app.education.semantic_frames import relation


class Classification(StrEnum):
    CORRECT = "CORRECT"
    PARTIALLY_CORRECT = "PARTIALLY_CORRECT"
    INCORRECT = "INCORRECT"
    OFF_TOPIC = "OFF_TOPIC"
    AMBIGUOUS = "AMBIGUOUS"
    NO_ANSWER = "NO_ANSWER"
    NEEDS_CLARIFICATION = "NEEDS_CLARIFICATION"


class Rubric(BaseModel):
    lesson_id: str
    subject_id: str
    topic_id: str
    skill_id: str
    question_id: str
    question: str
    expected: str
    alternatives: tuple[str, ...]
    misconceptions: tuple[str, ...]
    source: str
    difficulty: str = "introductory"


class Assessment(BaseModel):
    rubric: Rubric
    original: str
    classification: Classification
    relevant: bool | None
    supported: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)
    incorrect_claims: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    feedback: str
    mastery_eligible: bool
    uncertain: bool


def normalize(value):
    return " ".join(value.casefold().replace("’", "'").strip().rstrip(".!?।").split())


class QuestionAwareAssessmentEngine:
    def __init__(self, spec: SharedLessonSpecification, lesson_id: str):
        self.spec = spec
        self.questions = {c.question: self._rubric(c, lesson_id) for c in spec.concepts}

    def _rubric(self, c: Concept, lesson_id):
        return Rubric(
            lesson_id=lesson_id,
            subject_id=self.spec.subject,
            topic_id=self.spec.topic,
            skill_id=c.skill,
            question_id=self.spec.topic + "/" + c.skill,
            question=c.question,
            expected=c.definition,
            alternatives=c.alternatives,
            misconceptions=c.misconceptions,
            source="Built-in curriculum / " + self.spec.title + " / " + c.skill,
        )

    def assess(self, question, answer):
        rubric = self.questions[question]
        c = next(c for c in self.spec.concepts if c.skill == rubric.skill_id)
        value = normalize(answer)
        # Accept complete assertions only. A keyword inside a negation or contradictory clause is insufficient.
        for prefix in ("i think ", "my answer is ", "for example ", "the answer is "):
            value = value.removeprefix(prefix)
        value = value.removesuffix(". i am still learning").strip()
        correct = Classification.CORRECT
        partial = Classification.PARTIALLY_CORRECT
        wrong = Classification.INCORRECT

        def matches(items):
            return value in {normalize(x) for x in items}

        if not value or matches(
            ("i don't know", "i do not know", "i don't understand this topic", "no idea", "pass")
        ):
            kind = Classification.NO_ANSWER
        elif matches(c.alternatives):
            kind = correct
        elif (verdict := relation(c.skill,value)) is not None:
            kind = correct if verdict else wrong
        elif c.skill == "weighted-sum" and re.fullmatch(r"[+-]?\d{1,12}(?:\.\d{1,12})?", value):
            kind = correct if Decimal(value) == Decimal(c.alternatives[0]) else wrong
        elif matches(c.misconceptions):
            kind = wrong
        elif matches(c.partial):
            kind = partial
        elif any(matches(other.alternatives) for other in self.spec.concepts if other != c):
            kind = Classification.OFF_TOPIC
        elif re.search(r"\bor\b|\bmaybe\b", value):
            kind = Classification.AMBIGUOUS
        else:
            kind = Classification.NEEDS_CLARIFICATION
        feedback = {
            correct: "That answers the question. " + c.example,
            partial: "That addresses part of the idea. " + c.explanation,
            wrong: "Let's correct that. " + c.definition + " " + c.example,
            Classification.OFF_TOPIC: "That describes another concept. " + c.question + " " + c.example,
            Classification.NO_ANSWER: c.explanation + " " + c.example + " Try it in your own words.",
            Classification.AMBIGUOUS: "Which meaning do you intend? " + c.question,
            Classification.NEEDS_CLARIFICATION: "Could you explain that in another way? " + c.question,
        }[kind]
        return Assessment(
            rubric=rubric,
            original=answer,
            classification=kind,
            relevant=True
            if kind in (correct, partial, wrong)
            else False
            if kind == Classification.OFF_TOPIC
            else None,
            supported=[c.definition] if kind == correct else [],
            missing=[] if kind == correct else [c.definition],
            incorrect_claims=[answer] if kind == wrong else [],
            evidence=[answer] if kind in (correct, partial, wrong, Classification.OFF_TOPIC) else [],
            feedback=feedback,
            mastery_eligible=kind in (correct, wrong),
            uncertain=kind in (Classification.AMBIGUOUS, Classification.NEEDS_CLARIFICATION),
        )
