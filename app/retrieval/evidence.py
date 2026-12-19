"""Format references to uploaded data and validate numbered anchors in generated text."""

import re

FILLER = set("a an the of from in on for to and is are was were what which how much many does did do "
             "my notes document according page show me find list give report reported recorded value "
             "has have had its please about at by".split())


def terms(text):
    return set(re.findall(r"[^\W_]+", text.casefold())) - FILLER


def match_excerpts(rows, question):
    """Conservative literal lookup. Each requested clause must have a unique supporting sentence."""
    clauses = re.split(r"\s*;\s*", question.strip())
    if len(clauses) > 4:
        return "ambiguous", []
    hits = []
    for clause in clauses:
        wanted = terms(clause)
        if not wanted:
            return "ambiguous", []
        matches = {}
        for row in rows:
            for sentence in re.split(r"(?<=[.!?])\s+|\n+", row["body"]):
                if wanted <= terms(sentence):
                    matches.setdefault(sentence.strip(), row)
                    if len(matches) > 1:
                        return "ambiguous", []
        if not matches:
            return "missing", []
        sentence, row = next(iter(matches.items()))
        source = {key: row[key] for key in ("title", "page", "section")}
        source["body"] = sentence
        if source not in hits:
            hits.append(source)
    return "found", hits


def render_excerpts(status, sources):
    if status == "missing":
        return "I couldn't find enough evidence in the selected material."
    if status == "ambiguous":
        return "Please specify the document or narrow the question to one measurement."
    # Source text may contain bracketed numbers. Only application-supplied anchors are citations.
    lines = []
    for index, source in enumerate(sources, 1):
        quote = re.sub(r"\[(\d+)\]", r"(\1)", source["body"])
        lines.append(f"[{index}] {quote}")
    return check_citations("\n".join(lines), sources)


def asks_for_sources(question):
    return bool(re.search(r"\b(my|uploaded|our)\s+(notes|document|book|material)\b", question, re.I))


def check_citations(answer, sources):
    # Resolve anchors only against the exact passage snapshot used for this turn.
    ids = [int(index) for index in re.findall(r"\[(\d{1,5})\]", answer)]
    if any(i < 1 or i > len(sources) for i in ids):
        if sources:
            return "Relevant passages from your notes:\n" + "\n".join(
                f"[{i}] {r['body']}" for i, r in enumerate(sources, 1)
            )
        return "I could not verify a source for that explanation."
    return answer
