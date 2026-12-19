"""Lossless raw input lives in StudySessionConfig. Build bounded teaching units from it."""

import re
import unicodedata

MODULE = re.compile(
    r"^(?:module|chapter|unit|part|section|अध्याय|इकाई|मॉड्यूल|खंड)"
    r"(?:\s*[-:–—]?\s*(?:\d+(?:\.\d+)*|[ivxlcdm]+|[a-z]))?(?=\s|[.():–—-]|$)",
    re.IGNORECASE,
)
MARK = re.compile(
    r"^(?:(\d+(?:\.\d+)+)[.)]?|(?:\d+|[a-z]|[ivx]+)[.)]|\(\w{1,4}\)|[-*•●◦▪‣➢○])\s+", re.IGNORECASE
)
LIST = re.compile(r"(?<!\S)(?=(?:\d+(?:\.\d+)*[.)]|\([a-z0-9]{1,3}\)|[•●◦▪‣➢○])\s+)", re.IGNORECASE)


def bounded(text, limit=155):
    """Prefer phrase boundaries. Long OCR tokens also make forward progress."""
    start = 0
    while len(text) - start > limit:
        end = text.rfind(" ", start + limit // 2, start + limit + 1)
        if end < 0:
            end = start + limit
        yield text[start:end].strip()
        start = end
    if text[start:].strip():
        yield text[start:].strip()


def phrases(text):
    """Retain commas inside parentheses, quotes, number groups and abbreviations."""
    depth = 0
    quote = False
    start = 0
    for i, c in enumerate(text):
        if c == '"':
            quote = not quote
        elif not quote and c in "([{":
            depth += 1
        elif not quote and c in ")]}":
            depth = max(0, depth - 1)
        elif not depth and not quote and c in ",;।。؛，":
            if c == "," and i and text[i - 1].isdigit() and text[i + 1 : i + 2].isdigit():
                continue
            yield text[start:i]
            start = i + 1
    yield text[start:]


def fragments(text):
    # Discourse markers help segment prose while retaining each clause verbatim.
    items = list(phrases(text))
    if len(items) > 2:
        # The final conjunction in a list can introduce a distinct multiword topic.
        pair = re.split(r"\s+(?:and|और|aur)\s+", items[-1], flags=re.IGNORECASE)
        if len(pair) == 2 and all(2 <= len(t.split()) <= 6 for t in pair):
            items[-1:] = pair
    for phrase in items:
        for clause in re.split(
            r"(?<=[.!?।])\s+(?=[A-Z\u0900-\u097f])|"
            r"\s+(?=(?i:followed by|learners will|students will|इसके बाद|फिर हम|uske baad)\s)",
            phrase,
        ):
            clause = clause.strip()
            if clause:
                yield from bounded(clause)


def normalize(raw):
    text = unicodedata.normalize("NFC", raw).replace("\u00ad", "").replace("\u200b", "")
    text = re.sub(r"(?<=[a-z])-\r?\n[ \t]*(?=[a-z])", "", text)
    text = re.sub(
        r"(?i)(?<!\S)((?:\d+[.)][ \t]+)?(?:unit|module|chapter|अध्याय|इकाई)[ \t]+(?:\d+|[ivxlcdm]+)[ \t]*[:–—-])",
        r"\n\1",
        text,
    )
    text = re.sub(r"(?<=\S)(?=[•●◦▪‣➢○])", " ", text)
    return re.sub(r"[•●◦▪‣➢○](?!\s)", lambda m: m[0] + " ", text)


def structured(text):
    module = ""
    stack = []
    for line in normalize(text).expandtabs(4).splitlines():
        indent = len(line) - len(line.lstrip())
        line = " ".join(line.split())
        if not line or re.fullmatch(r"(?i)(?:page|पृष्ठ)\s+\d+(?:\s+(?:of|/)\s+\d+)?", line.strip(" -–—[]")):
            continue
        for item in LIST.split(line):
            item = item.strip()
            if not item:
                continue
            marker = MARK.match(item)
            depth = indent
            if (
                marker
                and marker[1]
                and marker[1].count(".") == 1
                and re.match(
                    r"(?:[×÷*/+=-]|[a-z]\s*[*/^+\d]|(?:radians?|degrees?|kg|km|cm|mm|m|s|mol|pa|hz)\b)",
                    item[marker.end() :],
                    re.IGNORECASE,
                )
            ):
                # Preserve measured values and scientific notation, e.g. 1.0 x 10^5 Pa.
                marker = None
            if marker:
                if marker[1]:
                    depth += marker[1].count(".")
                item = item[marker.end() :]
            if MODULE.match(item):
                stack = []
                # A module name remains a teaching unit even when no children follow.
                first, sep, body = item.partition(":")
                if sep and MODULE.fullmatch(first.strip()):
                    first, sep, body = body.strip().partition(":")
                    first = item.split(":", 1)[0] + ": " + first
                name, *rest = fragments(first)
                module = name.strip()
                yield (), module
                for extra in rest:
                    yield (module,), extra
                for extra in fragments(body):
                    yield (module,), extra
                continue
            head, colon, body = item.partition(":")
            heading = bool(colon and head.strip() and len(head) < 95 and not body.startswith("//"))
            if heading and not body.strip():
                depth -= 0.5
            while stack and stack[-1][0] >= depth:
                stack.pop()
            parents = ([module] if module else []) + [t for _, t in stack]
            if heading:
                parents_here = tuple(parents)
                yield parents_here, head.strip()
                for extra in fragments(body):
                    yield (*parents_here, head.strip()), extra
                stack.append((depth, head.strip()))
            else:
                first = None
                for title in fragments(item):
                    first = first or title
                    yield tuple(parents), title
                if first:
                    stack.append((depth, first))


def parse_syllabus(raw):
    if not raw.strip():
        return []

    def collect(pairs):
        result = []
        seen = {}
        for parents, title in pairs:
            title = title.strip()
            if not title:
                continue
            key = tuple(s.casefold().rstrip(".। ") for s in (*parents, title))
            if key in seen:
                seen[key]["occurrences"] += 1
                continue
            unit = {"title": title, "parents": list(parents), "occurrences": 1}
            seen[key] = unit
            result.append(unit)
        if not result or not any(any(c.isalnum() for c in u["title"]) for u in result):
            raise ValueError("No readable words were found in the syllabus.")
        # A bare module number is a grouping label, not a separate lesson.
        containers = {u["parents"][0] for u in result if u["parents"]}
        return [
            u
            for u in result
            if not (
                not u["parents"] and u["title"] in containers and MODULE.fullmatch(u["title"].rstrip(":"))
            )
        ]

    try:
        return collect(structured(raw))
    except (ValueError, IndexError):
        # One conservative recovery, preserving readable input even if markers are malformed.
        return collect(((), s) for s in bounded(" ".join(raw.split())))
