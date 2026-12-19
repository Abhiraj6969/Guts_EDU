"""Local educational requests. This interface cannot invoke external tools."""
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.cognition.study_intent import learning_goal, lesson_action


class StudyCall(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)
    name: Literal["learn", "roadmap", "notes", "section", "explain", "example",
                  "calculate", "evidence", "diagram", "start", "pause", "resume",
                  "doubt", "quiz", "evaluate", "revision", "end", "report", "switch", "language"]
    argument: str = Field(default="", max_length=800)

    @model_validator(mode="after")
    def check(self):
        required = self.name in {"learn","roadmap","notes","section","calculate","evidence","doubt","evaluate","switch","language"}
        if self.name == "language" and self.argument not in {"English","Hindi","Hinglish"}:
            raise ValueError("Unsupported language")
        if required != bool(self.argument) or "\x00" in self.argument:
            raise ValueError("Invalid classroom argument")
        return self


class ToolResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)
    status: Literal["ready", "pending", "unavailable"]
    message: str = Field(min_length=1, max_length=4000)


CONTROLS = {
    "start": r"(?:start|begin) (?:teaching|the lesson|the class)",
    "pause": r"(?:pause(?: (?:teaching|the lesson))?|hold on|stop speaking|give me a moment|ruko)",
    "resume": r"(?:resume(?: (?:teaching|the lesson))?|continue where we left off|pick up where we left off)",
    "quiz": r"(?:quiz me(?: on this lesson)?|test my understanding|ask me a question|give me a quiz)",
    "revision": r"(?:show my revision plan|what should i revise|what do i need to review)",
    "diagram": r"(?:draw|show|generate|make)(?: me)? (?:the |a |my )?(?:lesson |chapter )?(?:diagram|flowchart)",
    "example": r"(?:give|show) me (?:another |an? |one )?(?:worked )?example(?: of this)?",
    "explain": r"(?:explain (?:this|that|it) (?:more simply|again)|i (?:don't|do not) understand (?:that|this))",
    "report": r"(?:show|generate|make)(?: me)? (?:my |a )?(?:local )?(?:study|session) report",
    "end": r"(?:end|finish) (?:the |this |my )?(?:lesson|class)",
}
ARGUMENTS = {
    "roadmap": r"(?:make|prepare|create|show)(?: me)? (?:a |the )?(?:course )?(?:roadmap|outline) (?:for|on) (.+)",
    "section": r"(?:read|show|open)(?: me)? (?:the )?(?:notebook |notes )?section (.+)",
    "evidence": r"(?:find in my notes|search my notes for|look up in my notes) (.+)",
    "calculate": r"(?:calculate|compute|solve) (.+)",
    "doubt": r"(?:i have a (?:doubt|question) about|help me understand why) (.+)",
}


def parse_call(text, *, lesson=False, reviewing=False):
    if not isinstance(text, str) or not 0 < len(text) <= 800 or "\x00" in text:
        return None
    q = " ".join(text.split()).strip(" .!?।")
    q = re.sub(r"^(?:please |can you |could you |would you |कृपया |अभी |ab )+", "", q, flags=re.I)
    if not q:
        return None
    # Restrict spoken operators to arithmetic utterances. Never rewrite an ordinary sentence.
    expression = re.sub(r"^(?:calculate|compute|solve)\s+", "", q, flags=re.I)
    expression = re.sub(r"\s+(?:kit\s*na (?:hai|high)|kya hai|कितना है|हल करो|solve (?:karo|caro))$", "", expression, flags=re.I)
    operators = {"plus":"+","minus":"-","times":"*","multiplied by":"*","divided by":"/",
                 "जोड़":"+","गुणा":"*","भाग":"/"}
    expression = re.sub(r"(?<=\d)\s+("+"|".join(operators)+r")\s+(?=\d)",
                        lambda m: operators[m[1].casefold()],expression,flags=re.I)
    if expression != q and re.fullmatch(r"[\d\s()+*/×÷−.-]+", expression) and re.search(r"\d",expression):
        return StudyCall(name="calculate",argument=expression.replace(" ",""))
    from app.education.text_locale import LANGUAGES
    language = re.fullmatch(r"(?:(?:switch|change|speak|continue|reply|answer)(?: to| in)? |ab |अब )?(\S+)(?: (?:mein|me|main|में) (?:bolo|samjha+o|batao|बोलो|समझाओ|बताओ))?",q,re.I)
    if language and " " in q and language[1].casefold() in LANGUAGES:
        return StudyCall(name="language",argument=LANGUAGES[language[1].casefold()])
    if lesson:
        switch = re.fullmatch(r"(?:(?:switch|change|move)(?: (?:the )?(?:topic|subject))? to (.+)|(?:ab |अब )?(.+?) (?:par chalo|pe chalo|पर चलो|पर चलते हैं))",q,re.I)
        if switch and not re.search(r"\b(?:previous|earlier|back|not|don't|nahi|mat)\b", q, re.I):
            return StudyCall(name="switch",argument=switch[1] or switch[2])
    for action, pattern in (
        ("pause",r"(?:(?:abhi|zara|thoda|thodi der|थोड़ा|अभी) )?(?:rukk?o|ruk jao|pause (?:karo|kar do)|रुको|रुक जाओ|पढ़ाना रोको)"),
        ("resume",r"(?:अब )?(?:वापस |फिर से )?(?:पढ़ाना |पढ़ाई )?(?:शुरू करो|जारी रखो)"),
        ("quiz",r"(?:meri |मेरा )?(?:quiz lo|test lo|टेस्ट लो|सवाल पूछो)"),
        ("example",r"(?:ek |एक )?(?:aur |और )?(?:example|udaharan|उदाहरण) (?:do|dikhao|batao|samjhao|दो|बताओ)"),
        ("explain",r"(?:मुझे )?(?:समझ नहीं आया|फिर से समझाओ|आसान भाषा में समझाओ)")):
        if re.fullmatch(pattern,q,re.I):
            return StudyCall(name=action)
    if match := re.fullmatch(r"([\d\s()+*/×÷−.+-]+) (?:kitna hai|kya hai|कितना है|हल करो|solve karo)",q,re.I):
        return StudyCall(name="calculate",argument=match[1])
    for name, pattern in CONTROLS.items():
        if re.fullmatch(pattern, q, re.I):
            return StudyCall(name=name)
    for name, pattern in ARGUMENTS.items():
        if match := re.fullmatch(pattern, q, re.I):
            return StudyCall(name=name, argument=match[1])
    if goal := learning_goal(text):
        return StudyCall(name="learn" if goal.operation == "LEARN_SUBJECT" else "notes", argument=text)
    if lesson and (action := lesson_action(q)):
        return StudyCall(name="explain" if action == "simplify" else action)
    if reviewing:
        return StudyCall(name="evaluate", argument=text)
    return None


def section_text(notes, query):
    """Read existing edits without modifying the document or the teaching cursor."""
    matches = list(re.finditer(r"(?m)^(\d{2}(?:\.\d{2})?)\s{2,}(.+)$", notes))
    for i, match in enumerate(matches):
        if query.casefold() not in (match[1], match[1].lstrip("0"), match[2].casefold()):
            continue
        end = next((m.start() for m in matches[i+1:] if not m[1].startswith(match[1]+".")), len(notes))
        section = notes[match.start():end].strip()
        if len(section) > 3800:
            section = section[:3800] + "\nSee your notebook for the rest."
        return ToolResult(status="ready", message=section)
    return ToolResult(status="unavailable", message="Which section number or heading should I open?")
