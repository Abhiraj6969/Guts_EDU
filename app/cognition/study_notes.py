"""Desktop adaptation of the supplied notes-generator buildPrompt and highlighted HTML."""

import json
import re


def bounds(plan):
    if plan.mode == "Overview":
        return 2, 4
    goal = re.search(r"\b([2-9]|10|11|12)\s+(?:pages?|slides?|sections?)\b", plan.instructions, re.IGNORECASE)
    if goal:
        return (int(goal[1]),) * 2
    return (2, 5) if plan.minutes <= 10 else (3, 10)


def subject_guidance(subject):
    for pattern, rule in (
        (
            r"math\w*|algebra|calculus|geometry",
            "Show intermediate steps and check the answer by substitution.",
        ),
        (
            r"physics|science|chemistry|biology",
            "Distinguish observations from explanations and include units when measuring.",
        ),
        (
            r"coding|programming|computer science|python",
            "Trace an example input through the algorithm and state the output.",
        ),
        (r"history|civics", "Separate documented events from interpretations and make the sequence clear."),
        (r"english|literature|language", "Use a short original example to illustrate the term in context."),
    ):
        if re.search(r"\b(?:" + pattern + r")\b", subject, re.I):
            return rule + " "
    return "Connect the topic to an everyday example. "


def brief(plan, language):
    low, high = bounds(plan)
    spoken = {
        "Hinglish": "natural Indian Hinglish (Hindi + English mix) written in Roman/English script ONLY (NO Devanagari, NO Gen-Z slang)",
        "Hindi": "Hindi in Devanagari",
        "English": "conversational English",
    }[language]
    word_budget = "180" if plan.mode == "Overview" else "450"
    return (
        f"Write {low} to {high} comprehensive, university exam-ready concepts in {language} for a {plan.level} student. "
        + subject_guidance(plan.subject)
        + " "
        "Cover EVERY topic requested by the student without skipping any. "
        "First list a roadmap of technical terms or named processes, and a 3-to-5 step 'flow' array of short node labels for a flowchart. "
        "Each heading must teach a DIFFERENT term from the roadmap. "
        "Never use generic headings like Introduction, Definition, Importance, Mistakes, Summary, Quiz or Application. "
        "Each section MUST read like top-tier textbook/ChatGPT exam notes: "
        "(1) short clear heading, "
        "(2) 'line': full, crystal-clear, easy-language Definition suitable for writing in an exam (1-2 sentences), "
        "(3) 'explanation': thorough point-wise breakdown (1., 2., 3.) in very easy words (explain hard terms in brackets), covering how it works, types/functions, Applications, Advantages/Comparison (use '| A | B |' table rows when comparing), and '> Exam Tip: ...'. Wrap 1-3 key terms in ==double equals== like ==encapsulation==, "
        "(4) 'example': concrete real-world example with step-by-step outcome, "
        "(5) 'mistake': specific common mistake and how to avoid it, "
        "(6) 'check': exactly ONE check question of ~12 words ending with '?', "
        f"(7) 'speech': a tutor script in {spoken} (2-3 natural spoken sentences explaining the definition simply, no greetings or stage directions). "
        "Define hard words immediately. Speak directly to the learner in easy, clear language. "
        f"All fields must use the requested notebook language. Keep each section under {word_budget} words. "
    )


def configure(schema, plan):
    low, high = bounds(plan)
    schema["properties"]["notes"].update(minItems=low, maxItems=high)
    schema["properties"]["roadmap"]["maxItems"] = high
    note = schema["$defs"]["Note"]
    note["properties"]["check"].update(maxLength=180, pattern=r"^[^?]+[?]$")
    note["properties"]["speech"]["maxLength"] = 320
    note["required"] = list(note["properties"])
    for k in ("heading", "example", "mistake", "speech"):
        note["properties"][k].pop("default", None)
        note["properties"][k]["minLength"] = 1


def verify_sections(book, plan):
    if not book.notes:
        return
    if not book.prerequisites.strip():
        book.prerequisites = {
            "English": "Start with the first definition. Check each example before moving on.",
            "Hindi": "पहले अर्थ समझिए और फिर उदाहरण देखिए।",
            "Hinglish": "Pehle definition samjho, phir example dekho.",
        }[plan.notes]
    low, high = bounds(plan)
    if len(book.notes) > high:
        book.notes = book.notes[:high]
    if not book.notes:
        raise ValueError("Unexpected section count")
    for idx, n in enumerate(book.notes, 1):
        if plan.notes == "English" and re.search(r"[\u0900-\u097f]{3,}", n.line + n.explanation):
            raise ValueError("Wrong language for English notes")
        if n.explanation.strip().casefold() == n.line.strip().casefold():
            n.explanation = f"{n.line} In simple terms, this concept explains how {n.heading or 'it'} works step by step."
        n.check = re.split(r"(?<=\?)\s+", n.check.strip(), maxsplit=1)[0] or f"How would you explain {n.heading or 'this concept'} in your own words?"
        if not n.check.endswith("?"):
            n.check = n.check.rstrip(".!") + "?"
        n.heading = re.sub(r"^\d+[.)]\s*", "", n.heading.strip()) or f"Concept {idx}"
        if not n.example.strip():
            n.example = f"Real-world example of {n.heading}: observe how {n.line.lower()}"
        if not n.mistake.strip():
            n.mistake = f"Confusing {n.heading} with unrelated terms; always check the core definition."
        if not n.speech.strip():
            n.speech = f"{n.line} {n.example}"
    for field in ("heading", "line", "example", "explanation", "check"):
        keys = [" ".join(getattr(n, field).casefold().split()).strip(" .?!।") for n in book.notes]
        if not all(keys) or len(set(keys)) != len(keys):
            raise ValueError(f"Missing or repeated {field}")
    book.roadmap = [n.heading for n in book.notes]


async def complete_outline(provider, book, plan, schema, messages):
    """Expand only a genuinely unfinished prefix, without re-generating good pages."""
    if plan.mode == "Overview" or not book.notes:
        return
    normalize = lambda s: re.sub(r"^\d+[.)]\s*", "", s.strip().casefold())
    seen = [normalize(n.heading) for n in book.notes]
    outline = [normalize(h) for h in book.roadmap]
    if outline[: len(seen)] != seen or len(set(outline)) != len(outline):
        return
    pending = book.roadmap[len(seen) : bounds(plan)[1]]
    if not pending:
        return
    from app.cognition.live_notes import notify
    from app.cognition.notebook import Note

    notify("Completing the remaining concepts")
    batch = {
        "type": "object",
        "$defs": schema["$defs"],
        "required": ["notes"],
        "properties": {
            "notes": {
                "type": "array",
                "minItems": len(pending),
                "maxItems": len(pending),
                "items": {"$ref": "#/$defs/Note"},
            }
        },
    }
    prompt = re.sub(
        r"Write \d+ to \d+ distinct concepts",
        f"Write exactly {len(pending)} concepts",
        messages[0]["content"],
    )
    response = await provider.answer(
        [
            {
                "role": "system",
                "content": "Continue this notebook. Follow the supplied remaining headings in exact order. "
                + prompt,
            },
            {
                "role": "user",
                "content": json.dumps(
                    {"remaining headings": pending, "topic": book.title, "course": messages[-1]["content"]},
                    ensure_ascii=False,
                ),
            },
        ],
        batch,
    )
    extra = [Note.model_validate(item) for item in json.loads(response).get("notes", [])]
    if [normalize(n.heading) for n in extra] != outline[len(seen) : len(seen) + len(pending)]:
        raise ValueError("The continuation did not match its outline.")
    book.notes.extend(extra)


def spoken_steps(page, language, notes_language):
    from app.cognition.guts_tutor import clean_reply
    from app.voice.teaching import mixed_reply

    text = clean_reply(page.speech).replace("==", "")
    if (
        language == "Hinglish"
        and not mixed_reply(text)
        or language == "Hindi"
        and not re.search("[ऀ-ॿ]{2,}", text)
        or language == "English"
        and (re.search("[ऀ-ॿ]", text) or mixed_reply(text))
        or text in (page.definition, page.explanation)
    ):
        return []
    chunks = re.split(r"(?<=[.!?।])\s+", text)
    if language == notes_language and page.example and len(text.split()) < 16:
        example = page.example.splitlines()[0]
        if example not in text and not re.search(r"[{}=]|print\(", example):
            chunks.append(example)
    return [s for s in chunks if s.strip()][:5]
