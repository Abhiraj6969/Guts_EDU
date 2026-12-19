"""Index reviewed lesson data by topic, skill and language, without duplicating prose."""
from dataclasses import dataclass
import re

from app.education.hinglish import HINGLISH_NN, HINGLISH_AI
from app.education.verified_lessons import Concept, SPECS
from app.education.worked import FORMULAS, Formula


@dataclass(frozen=True)
class Entry:
    topic: str
    subject: str
    concept: Concept
    related: tuple[str, ...]
    formula: Formula | None
    languages: tuple[str, ...]
    source: str
    status: str = "project-reviewed"

    @property
    def identifier(self):
        return f"{self.topic}/{self.concept.skill}"

    def wording(self, language):
        if language == "Hinglish" and language in self.languages:
            return HINGLISH[self.topic, self.concept.skill]
        return self.concept if language == "English" else None


HINGLISH = {(s.topic, c.skill): c for s in (HINGLISH_NN, HINGLISH_AI) for c in s.concepts}
RELATED = {"weighted-sum": ("inputs", "weights", "bias"), "weights": ("inputs",),
           "testing": ("training",), "generalization": ("testing",)}
SUBJECTS = {s.topic: s.subject for s in SPECS}
INDEX = {
    (spec.topic, c.skill): Entry(
        spec.topic, spec.subject, c,
        RELATED.get(c.skill, ()) if spec.topic == HINGLISH_NN.topic else (),
        FORMULAS.get((spec.topic, c.skill)),
        ("English", "Hinglish") if (spec.topic, c.skill) in HINGLISH else ("English",),
        f"app/education/verified_lessons.py#{spec.topic}/{c.skill}",
    )
    for spec in SPECS for c in spec.concepts
}


def identify(topic, question):
    """Match complete skill names in the active lesson. Preserve comparison order."""
    text = " ".join(re.findall(r"\w+", question.casefold()))
    hits = []
    for scope, skill in INDEX:
        if scope != topic:
            continue
        name = skill.replace("-", " ")
        if skill in ("weights", "inputs"):
            name = name[:-1] + "s?"
        elif skill == "bias":
            name += "(?:es)?"
        elif skill in ("loop", "denominator"):
            name += "s?"
        match = re.search(r"\b" + name + r"\b", text)
        if match:
            hits.append((match.start(), skill))
    return [skill for _, skill in sorted(hits)]


def definitions(topic, skills, language):
    parts = []
    for skill in skills:
        item = INDEX.get((topic, skill))
        wording = item.wording(language) if item else None
        if not wording:
            return None
        parts.append(wording.definition)
    return " ".join(parts) or None
