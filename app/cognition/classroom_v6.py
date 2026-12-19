"""Session planning and notebook assembly for the desktop classroom."""

import asyncio
import json
import re
from dataclasses import dataclass, field

from app.cognition.lesson_plan import prepare_lesson
from app.cognition.live_notes import notify, study_plan
from app.cognition.syllabus import parse_syllabus
from app.verification.education import check_reasoning, unnumber

CLARIFY = (
    "Do you mean differentiation and derivatives in calculus, mathematical proofs, "
    "or derivation in formal logic?"
)


def ambiguous(text):
    return bool(
        re.search(r"\bderivations?\b", text, re.IGNORECASE)
        and not re.search(
            r"\b(?:of|in formal logic|proofs?|differentiation|calculus|derivatives?)\b", text, re.IGNORECASE
        )
    )


@dataclass
class StudySessionConfig:
    name: str
    level: str
    subject: str
    topic: str
    syllabus: str = ""
    minutes: int = 60
    mode: str = "Detailed"
    notes: str = "English"
    teaching: str = "Hinglish"
    instructions: str = ""
    objectives: str = ""
    input_language: str = "English"
    structured_syllabus: list[dict] = field(default_factory=list)
    session_number: int = 1
    institution: str = ""
    delivery_speed: str = "Natural"

    def __post_init__(self):
        self.topic = self.topic.strip(" .!?।")

    def validate(self):
        if self.delivery_speed not in ("Natural","Slower","Faster"):
            raise ValueError("Select a speaking pace.")
        if not all(s.strip() for s in (self.name, self.level, self.subject, self.topic)):
            raise ValueError("Enter your name, level, subject and topic.")
        if ambiguous(self.topic):
            raise ValueError(CLARIFY)
        if self.mode == "Custom" and not self.instructions.strip():
            raise ValueError("Describe your custom goals, examples and practice preferences.")

    def outline(self):
        self.validate()
        units = parse_syllabus(self.syllabus)
        topic_list_mode = False
        if not units:
            from app.education.calculus_v6 import RULES, supported

            if supported(self):
                units = [{"title": t, "parents": [], "occurrences": 1} for t in RULES]
            else:
                parts = [p.strip(" .") for p in re.split(r"[,;\n]+", self.topic) if p.strip(" .")]
                topic_items = parts if len(parts) >= 2 else [self.topic]
                topic_list_mode = len(parts) >= 2
                units = [{"title": t, "parents": [], "occurrences": 1} for t in topic_items]
        self.structured_syllabus = units
        if topic_list_mode:
            selected = []
            for unit in units:
                t = unit["title"]
                unit.update(heading=t, session=1)
                selected.append(t)
            return selected, []
        basic = 3 if self.mode == "Overview" else 7
        if re.search("beginner|primary", self.level, re.IGNORECASE):
            basic += 2
        budget = self.minutes
        number, count = 1, 0
        selected, later = [], []
        for unit in units:
            t = " › ".join([*unit["parents"], unit["title"]])
            cost = basic + 3 * bool(re.search("proof|rule|practice|principles|numerical", t, re.IGNORECASE))
            if count and (budget < cost or count >= 10):
                number += 1
                budget, count = self.minutes, 0
            unit.update(heading=t, session=number)
            if number == self.session_number:
                selected.append(t)
            elif number > self.session_number:
                later.append(t)
            count += 1
            budget -= cost
        if not selected:
            raise ValueError("This syllabus has no further sessions. Return to setup to select a new topic.")
        return selected, later


Session = StudySessionConfig


@dataclass
class Page:
    title: str
    definition: str
    explanation: str
    example: str
    mistake: str
    question: str
    speech: str
    alternate: str
    status: str
    graph: bool = False
    objective: str = ""
    prerequisite: str = ""
    flow: str = ""
    roadmap: str = ""
    section_start: bool = True
    ml_unit: int = 0
    narrated: bool = False
    image_url: str = ""
    image_credit: str = ""
    images: list[dict] = field(default_factory=list)


async def generate(session, teacher, progress, completed=None):
    token = study_plan.set(session)
    try:
        return await _generate(session, teacher, progress, completed)
    finally:
        study_plan.reset(token)


async def _generate_topic_batch(session, teacher, batch_headings, start_idx):
    """Generate 1 detailed exam-ready slide per topic in a fast parallel batch."""
    from app.cognition.notebook import Notebook
    from app.cognition.study_notes import brief

    joined = "\n".join(f"{start_idx + i}. {t}" for i, t in enumerate(batch_headings))
    prompt = (
        f"Subject: {session.subject} ({session.level}).\n"
        f"Generate EXACTLY {len(batch_headings)} notes in `notes` — ONE detailed note for EACH topic below in exact order:\n"
        f"{joined}\n\n"
        "For EACH topic include: "
        "heading (exact topic name), line (clear exam-ready Definition), "
        "explanation (detailed point-wise breakdown 1., 2., 3. with ==highlighted== terms, '| A | B |' comparison if relevant, Applications, and '> Exam Tip: ...'), "
        "example (real-world example), mistake (prevention / common mistake), check (1 question ending with '?'), "
        f"and speech (2-3 natural spoken sentences in {session.teaching}, Roman script only if Hinglish). "
        "Also include `flow` (3-5 short flowchart node labels)."
    )
    schema = Notebook.model_json_schema()
    schema["required"] = list(schema["properties"])
    messages = [
        {"role": "system", "content": brief(session, session.notes)},
        {"role": "user", "content": prompt},
    ]
    raw = await teacher.provider.answer(messages, schema)
    book = Notebook.model_validate_json(raw)
    flow_str = " → ".join(book.flow[:5]) if book.flow else ""
    out = []
    for i, heading in enumerate(batch_headings):
        n = book.notes[i] if i < len(book.notes) else None
        title = heading
        defn = (n.line if n and n.line.strip() else f"{heading} is a core concept in {session.subject}.").strip()
        exp = (n.explanation if n and n.explanation.strip() else defn).strip()
        ex = (n.example if n and n.example.strip() else f"Practical example of {heading} in {session.subject}.").strip()
        mis = (n.mistake if n and n.mistake.strip() else f"Confusing {heading} with related terms.").strip()
        chk = (n.check if n and n.check.strip() else f"How would you define {heading} in an exam?").strip()
        sp = (n.speech if n and n.speech.strip() else f"{defn} {ex}").strip()
        out.append((
            heading,
            [Page(
                title,
                defn,
                exp,
                ex,
                mis,
                chk,
                sp,
                "",
                "Detailed exam-ready notes",
                objective=book.objective or f"Master {heading}",
                section_start=True,
                narrated=False,
                prerequisite=book.prerequisites or "",
                flow=flow_str or f"{heading} → Key Mechanism → Application",
            )],
        ))
    return out


async def _generate(session, teacher, progress, completed):
    from app.education.calculus_v6 import calculus_page, resolve, supported
    from app.education.proofs_v6 import proof_page, proof_type

    notify("Reading your syllabus")
    await asyncio.sleep(0)
    notify("Organizing topics")
    previous = {
        unit["heading"]: unit
        for unit in session.structured_syllabus
        if completed and unit["heading"] in completed
    }
    selected, later = await asyncio.to_thread(session.outline)
    notify("Preparing learning roadmap")
    units = {u["heading"]: u for u in session.structured_syllabus}
    pages = []
    preferences = " ".join(filter(None, (session.instructions, session.objectives)))
    headings = (
        selected + later
        if supported(session)
        and len(selected + later) <= 10
        and not preferences
        and all(resolve(units[h]["title"]) for h in selected + later)
        else selected
    )
    notify("Plan", (headings, later))
    # Fast parallel batch path when user provides a multi-topic list (e.g., 27 topics -> 1 slide per topic)
    if (
        len(headings) >= 2
        and not later
        and not session.syllabus.strip()
        and not supported(session)
        and not any(completed and h in completed for h in headings)
    ):
        progress(f"Generating {len(headings)} topics in parallel...", pages)
        batch_size = 7
        batches = [(headings[i : i + batch_size], i + 1) for i in range(0, len(headings), batch_size)]
        results = await asyncio.gather(*(_generate_topic_batch(session, teacher, b, idx) for b, idx in batches))
        from workspace.image_finder import EducationalImageFinder

        finder = EducationalImageFinder()
        flat_pages = []
        for batch_res in results:
            for heading, section in batch_res:
                flat_pages.append((heading, section))

        async def attach_image(heading, section):
            try:
                imgs = await asyncio.to_thread(finder.search_images, f"{session.subject} {heading}".strip(), 2)
                if imgs:
                    section[0].images = imgs
                    section[0].image_url = imgs[0].get("url", "")
                    section[0].image_credit = imgs[0].get("credit", "") or imgs[0].get("title", "")
            except Exception:
                pass

        # Fetch images in parallel for the first 6 slides + every 3rd slide so it stays fast
        img_tasks = [
            attach_image(h, sec)
            for idx, (h, sec) in enumerate(flat_pages)
            if idx < 6 or idx % 3 == 0
        ]
        if img_tasks:
            await asyncio.gather(*img_tasks)
        for heading, section in flat_pages:
            pages.extend(section)
            notify("Section", (heading, section))
        return pages, later
    for heading in headings:
        if completed and heading in completed:
            if heading in previous:
                units[heading].update(previous[heading])
            pages.extend(completed[heading])
            continue
        progress(heading, pages)
        await asyncio.sleep(0)
        title = units[heading]["title"]
        key = resolve(title)
        from app.education import ml_course
        intro=ml_course.introductory(session.subject,title)
        if (intro and session.notes=="English" and session.mode!="Custom"
                and not preferences):
            section=ml_course.pages(session)
            units[heading].update(module=1,subject="Machine Learning",
                                  subtopics=[p.title for p in section],roadmap=list(ml_course.MODULES))
        elif (
            proof_type(heading)
            and session.notes == "English"
            and not preferences
            and session.subject.casefold()
            in ("mathematics", "maths", "math", "logic", "geometry", "formal logic")
        ):
            section = [await asyncio.to_thread(proof_page, proof_type(heading))]
        elif supported(session) and key and not preferences:
            notify("Computing and checking the worked example")
            section = [await asyncio.to_thread(calculus_page, key)]
        else:
            if ambiguous(heading):
                raise ValueError(CLARIFY)
            source = ""
            request = heading
            if (
                heading != session.topic
                or preferences
                or session.mode == "Custom"
                or session.subject.casefold() != heading.casefold()
            ):
                request = title
                source = (
                    f"Course context: {session.subject}, {session.level}, {session.topic}. "
                    f"Section path: {heading}. Teach this specific section only. "
                    f"Mode {session.mode}. Student preferences: {preferences}"
                )
                if heading == session.topic and not preferences:
                    request = heading
                    if heading.casefold() in ("python", "artificial intelligence", "neural networks"):
                        source = ""
            if intro:
                source+="\nBegin with labelled cat and dog photos. Contrast learned patterns with explicit rules. Check understanding after examples. Reference notes:\n"
                source+="\n".join(r.definition+" "+r.example for r in ml_course.LESSONS)
            if len(title.split()) >= 10:
                index = next(i for i, u in enumerate(session.structured_syllabus) if u["heading"] == heading)
                adjacent = session.structured_syllabus[max(0, index - 1) : index + 2]
                source += "\nSurrounding syllabus for context: " + " / ".join(u["title"] for u in adjacent)
                source += "\nIdentify the main learning objective of the requested passage. Give it a short descriptive title and build a coherent teaching sequence for its concepts."
            chapter, _, _ = await prepare_lesson(
                teacher,
                request,
                source,
                session.notes,
                depth="detailed" if session.mode != "Overview" else "standard",
            )
            if chapter.get("clarification") or not chapter.get("notes"):
                raise ValueError(chapter.get("clarification") or "Missing notes")
            problem = chapter.get("worked_example", "")
            if re.match(r"^(?:worked_example\s*=\s*)?\{", problem):
                try:
                    obj = json.loads(problem[problem.index("{") :])
                    if isinstance(obj, dict) and set(obj) == {"problem"} and isinstance(obj["problem"], str):
                        problem = obj["problem"]
                except ValueError:
                    pass
            solution = chapter.get("solution_steps", [])
            result = chapter.get("example_result", "")
            for date in re.findall(r"\b(?:1[0-9]{3}|20[0-9]{2})\b", result):
                if re.search(
                    r"\b(?:in|during|since|year)\s+" + date + r"\b", result, re.IGNORECASE
                ) and not re.search(r"\b" + date + r"\b", "\n".join([problem, *solution])):
                    raise ValueError("The conclusion introduces a year without evidence. Narrow the example.")
            worked = "\n".join(
                filter(
                    None,
                    [
                        problem,
                        *solution,
                        result,
                    ],
                )
            )
            if (not worked and not chapter.get("spec_id")) or chapter["title"].endswith("(source excerpts)"):
                raise ValueError("Missing worked example. Narrow the section and retry.")
            section = []
            roadmap = [unnumber(t) for t in chapter.get("roadmap", []) if t.strip()]
            units[heading]["roadmap"] = roadmap or [n["line"] for n in chapter["notes"]]
            units[heading]["interpreted_title"] = chapter["title"]
            units[heading]["learning_objective"] = chapter.get("objective", "")
            for i, n in enumerate(chapter["notes"]):
                caption = n.get("heading") or n["line"].split(". ")[0]
                body=n["explanation"]
                if chapter.get("spec_id") and n.get("example"):
                    body=body.replace(n["example"],"",1).strip() or body
                if chapter.get("spec_id") and i < len(roadmap):
                    caption = roadmap[i]
                if len(caption) > 65 or caption.casefold() == title.casefold():
                    caption = f"{i + 1}/{len(chapter['notes'])}"
                section.append(
                    Page(
                        (heading if len(heading) <= 85 else chapter["title"]) + " · " + caption,
                        n["line"],
                        body,
                        "\n".join(dict.fromkeys(filter(None,(n.get("example"),worked if i==0 else "")))),
                        "\n".join(dict.fromkeys(filter(None,(n.get("mistake"),chapter.get("common_mistake") if i==0 else "")))),
                        n["check"],
                        n.get("speech",""),
                        "",
                        "Structural checks only · review conceptual claims",
                        objective=chapter.get("objective", ""),
                        section_start=i == 0,
                        narrated=bool(n.get("speech") and n.get("heading")),
                        prerequisite=chapter.get("prerequisites", ""),
                        flow=" → ".join(chapter.get("flow", [])) if i == 0 else "",
                        roadmap="\n".join("- " + t for t in roadmap)
                        if i == 0 and not session.syllabus.strip()
                        else "",
                    )
                )
        notify("Verifying section")
        # Fetch an educational visual reference image for the section's lead page
        if section and not any(getattr(p, "image_url", "") for p in section):
            try:
                from workspace.image_finder import EducationalImageFinder

                finder = EducationalImageFinder()
                short_topic = units[heading]["title"].split(",")[0].strip()[:60]
                imgs = await asyncio.to_thread(finder.search_images, f"{session.subject} {short_topic}".strip(), 3)
                if not imgs and session.subject.strip():
                    imgs = await asyncio.to_thread(finder.search_images, session.subject.strip(), 3)
                if imgs:
                    section[0].images = imgs
                    section[0].image_url = imgs[0].get("url", "")
                    section[0].image_credit = imgs[0].get("credit", "") or imgs[0].get("title", "")
            except Exception:
                pass
        for page in section:
            await asyncio.to_thread(
                check_reasoning, f"{page.definition}\n{page.explanation}\n{page.example}\n{page.mistake}"
            )
            if any(
                not t.strip() or re.search(r"(\[Incomplete response:|…$|\.\.\.$)", t)
                for t in (page.definition, page.explanation, page.question)
            ):
                raise ValueError("Incomplete concept. Try again with a narrower section.")
            if any(
                p.definition.casefold() == page.definition.casefold() and p.explanation == page.explanation
                for p in pages
            ):
                raise ValueError("The model repeated a concept. Retry the unfinished section.")
            pages.append(page)
        notify("Section", (heading, section))
        await asyncio.sleep(0)
    return pages, later
