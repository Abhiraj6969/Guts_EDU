"""Honor an explicit one- or two-sentence answer request."""

import re


def sentence_limit(question):
    match = re.search(r"\b(one|two|1|2)\s+(?:short\s+)?sentences?\b", question, re.I)
    if match:
        return {"one": 1, "two": 2, "1": 1, "2": 2}[match[1].lower()]
    if re.search(r"\b(?:give|provide|offer)(?: me)? a (?:short|brief) (?:correction|example|explanation|answer)\b", question, re.I):
        return 2
    return None


def concise_answer(text, count, *, streaming=False):
    if not count:
        return text
    clean = re.sub(
        r"^(?:(?:great|good) question[!.]\s*|(?:sure|of course)[!,.]\s*)+", "", text.strip(), flags=re.I
    )
    if streaming:
        # Wait until a leading acknowledgement can be distinguished from an answer.
        prefix = clean.casefold().rstrip("!.,")
        if any(phrase.startswith(prefix) for phrase in ("great question", "good question", "sure", "of course")):
            return ""
        # A digit at a chunk boundary might belong to the next numbered sentence.
        clean = re.sub(r"(?<=[.!?।])\s+\d+$", "", clean)
    sentences = re.split(r"(?<=[.!?।])\s+(?=[^\d]|\d+\s)", clean)
    return " ".join(sentences[:count]).strip() or text
