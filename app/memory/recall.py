"""Explicit learner-controlled facts, study routines and goals."""

import re
from uuid import uuid4

PREFIXES = {
    "remember that ": "fact",
    "my learning goal is ": "goal",
    "remember my study routine ": "routine",
    "remember this correction ": "correction",
}


def remember_command(db, question):
    for prefix, kind in PREFIXES.items():
        if question.casefold().startswith(prefix):
            note = question[len(prefix) :].strip()
            if note:
                db.execute(
                    "INSERT INTO memories(id,kind,content) VALUES (?,?,?)", (str(uuid4()), kind, note[:800])
                )
                return "Saved to your study memory."
    return None


def recall(db, query):
    terms = set(re.findall(r"[\w\u0900-\u097f]+", query.casefold()))
    candidates = []
    for row in db.execute("SELECT kind,content FROM memories ORDER BY rowid DESC LIMIT 100"):
        overlap = len(terms.intersection(re.findall(r"[\w\u0900-\u097f]+", row["content"].casefold())))
        score = overlap + (row["kind"] in ("goal", "correction"))
        if score:
            candidates.append((score, dict(row)))
    candidates.sort(key=lambda item: item[0], reverse=True)
    return [entry for _, entry in candidates[:3]]
