"""Select local capabilities without a model call."""

import re
from dataclasses import dataclass

from app.cognition.facts import definition
from app.verification.quantities import check_claim

GREETINGS = {
    "hi": "Hi!",
    "hello": "Hello!",
    "hey": "Hey!",
    "good morning": "Good morning!",
    "good evening": "Good evening!",
    "namaste": "Namaste!",
    "नमस्ते": "नमस्ते!",
    "thanks": "You're welcome.",
    "thank you": "You're welcome.",
}


@dataclass(frozen=True)
class Activation:
    reply: str | None = None
    math: bool = False
    memory: bool = False
    retrieval: bool = False
    teaching: bool = False
    planning: bool = False
    sources_required: bool = False
    output_format: str = "text"

    def path(self, resolved=None):
        if self.reply is not None or resolved is not None:
            return "fast"
        return "deep" if self.planning else "smart"


class DynamicCognitiveRouter:
    def route(self, question, *, lesson=False, curriculum="general"):
        q = " ".join(question.casefold().split()).strip(" ,.!?")
        greeting = re.sub(r"(?:,? (?:guts|jarvis))$", "", q)
        if greeting in GREETINGS:
            return Activation(reply=GREETINGS[greeting])
        check = check_claim(question)
        if check is not None:
            return Activation(reply=check.explanation, math=True)
        fact = definition(question, curriculum=curriculum)
        if fact:
            return Activation(reply=fact)
        math = bool(
            re.search(
                r"(?:[x\d]\s*[-+*/^=×÷−]|^(?:what is )?\d+(?:\.\d+)?$)|"
                r"\b(solve|simplify|differentiate|integrate|determinant|limit|calculate|derivative|transpose|dot|cross|probability)\b",
                q,
            )
        )
        memory = bool(re.search(r"\b(my|remember|previous|earlier|again|last time|we discussed|i said)\b", q))
        casual = bool(
            re.search(
                r"\b(joke|chat|feeling|your name|how are you|how's it going|hi there|hello there|see you|good night|bye|okay|thanks)\b",
                q,
            )
        )
        if q in {"tell me a joke", "tell me a study joke"}:
            return Activation(reply="Why did the math book need a break? It had too many problems.")
        educational = not casual and (
            lesson
            or len(q.split()) <= 2
            or "?" in question
            or bool(
                re.search(
                    r"\b(explain|teach|lesson|learn|study|practice|summarize|notes|quiz|compare|define|derive|why|what|how|solve|example|chapter|homework)\b",
                    q,
                )
            )
        )
        sources = bool(re.search(r"\b(documents?|passages?|textbooks?|files?|citations?|notes)\b", q))
        multiple = bool(re.search(r"\b(both|each|several|multiple|two|all|across)\b", q))
        comparison = bool(re.search(r"\b(compare|contrast|versus|vs|distinguish|differentiate between|"
                                    r"differences? between|similarities between|differ from)\b", q))
        authoring = bool(re.search(r"\b(create|build|write|design|prepare|draft|plan|make|generate)\b", q))
        artifact = re.search(r"\b(lesson|course|worksheet|curriculum|quiz|table|outline)\b", q)
        complex_task = (comparison or (sources and multiple) or
                        (authoring and artifact is not None and artifact[1] != "table") or
                        bool(re.search(r"\b(multi.step|step.by.step)\b|\x60", q)))
        educational = educational or complex_task or sources
        return Activation(
            math=math, memory=memory, retrieval=educational, teaching=educational, planning=complex_task,
            sources_required=sources, output_format=artifact[1] if authoring and artifact else "text"
        )
