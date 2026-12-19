"""Bounded, session-local references for desktop tutoring."""
from dataclasses import dataclass, field
import re


@dataclass
class Dialogue:
    subject: str = ""
    topic: str = ""
    objective: str = ""
    language: str = ""
    question: str = ""
    answer: str = ""
    entity: str = ""
    document: str = ""
    page: int | None = None
    level: str = ""
    misconceptions: list[str] = field(default_factory=list)
    pending: list[str] = field(default_factory=list)
    transitions: list[str] = field(default_factory=list)
    example: str = ""
    skill: str | None = None
    detached: bool = False
    calculation: int = 0
    selected: int | None = None
    concepts: list[str] = field(default_factory=list)

    def remember(self, question, answer, skill, follow):
        if not follow:
            self.calculation, self.selected = 0, None
            self.entity = question[:180]
            self.objective = skill or self.entity
            self.skill = skill
            self.document, self.page, self.example = "", None, ""
        self.question, self.answer = question[:300], answer[:700]
        if re.search(r"\b(example|illustrat\w*|demonstrat\w*)\b", question, re.I) or (
            not self.example and len(numbers(answer)) >= 2
        ):
            if not self.example or not re.search(r"\b(previous|earlier|last|same)\b", question, re.I):
                self.example = self.answer

    def reference(self, question):
        data = dict(topic=self.topic, focus=self.entity, question=self.question, answer=self.answer)
        if self.example and re.search(r"\b(example|calculation|number|value|figure|equation)\b", question, re.I):
            data["worked_example"] = self.example
            ordinal = re.search(r"\b(first|second|third|fourth|last)\s+(number|value|figure)\b", question, re.I)
            if ordinal:
                index = ["first", "second", "third", "fourth", "last"].index(ordinal[1].lower())
                values = numbers(self.example)
                if index == 4:
                    index = -1
                if not values or index >= len(values):
                    return None
                data["selected_value"] = values[index]
                self.selected = index
        elif re.search(r"\b(first|second|third|fourth|last)\s+(number|value|figure)\b", question, re.I):
            return None
        return data


def numbers(text):
    return re.findall(r"(?<![\w\[])[+-]?\d+(?:\.\d+)?(?![\w\]])", re.sub(r"\[\d+\]", "", text))


def is_reference(q):
    return bool(re.search(
        r"^(why|how|elaborate|continue|simplify)( please)?$|"
        r"\b(this|that|it|those|these|same thing|previous example|earlier example|"
        r"(another|different|new|one more) (worked |numerical )?example|more simply|simpler terms|rephrase|again|"
        r"(first|second|third|fourth|last) (number|value|figure))\b", q))


def transition(q):
    return re.fullmatch(r"(?:please )?(?:change|move|switch|shift)(?: (?:the )?(?:topic|subject|lesson))? to (.+)", q)


def source_request(q):
    return bool(re.search(r"\b(page|source|document|notes|textbook|citation)\b", q)
                and re.search(r"\b(where|which|locate|show|find|cite|point)\b", q))
