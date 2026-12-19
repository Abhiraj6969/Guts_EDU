"""Prepare a local lesson and validate the material before publishing it to Qt."""
import asyncio
from app.core.trace import mark, notebook_progress
import re
from fractions import Fraction

from app.cognition.supervisor import Supervisor, Task, Worker
from app.verification.quantities import check_claim
from app.verification.education import unnumber, check_reasoning
from education.chapter import chapter_diagram


def validate(chapter):
    if chapter.get("clarification"):
        return True
    if not chapter.get("title", "").strip() or not chapter.get("notes"):
        return False
    supplements = [chapter.get(key, "") for key in ("worked_example", "example_result", "common_mistake", "objective", "prerequisites")]
    for field in supplements + chapter.get("solution_steps", []):
        for sentence in re.split(r"(?<=[.!?])\s+|\n", field):
            claim = check_claim(sentence)
            if claim and claim.valid is False:
                return False
    for note in chapter["notes"]:
        for key in ("line", "explanation", "check"):
            if not note.get(key, "").strip():
                return False
        for key in ("line", "explanation","example","mistake","speech"):
            for sentence in re.split(r"(?<=[.!?])\s+|\n", note.get(key,"")):
                claim = check_claim(sentence)
                if claim and claim.valid is False:
                    return False
    return True


def notebook_text(chapter, level="introductory", depth="standard"):
    if chapter.get("clarification"):
        return ""
    notes = chapter["notes"]
    ai = chapter.get("spec_id") == "artificial-intelligence"
    mixed = chapter.get("spec_language") == "Hinglish"
    sections = [f"# {chapter['title']}", "", "01  Course roadmap"]
    if ai:
        sections += [
            "1. Intelligent systems and decisions   2. Python and data   3. Probability and vectors",
            "4. Preparing examples   5. Learning from labels   6. Finding patterns without labels",
            "7. Evaluating errors   8. Neural networks   9. Generative models   10. Build and test a classifier",
            "", "02  First module | From a task to a prediction",
            "Prerequisites | Counting, fractions and comparing objects. No programming required.",
            "Goal | Identify an input, a label and a prediction. Test a classifier on new photos.",
            "A rule follows a condition written by a person. A learned classifier estimates a decision rule from examples.",
        ]
    else:
        roadmap = chapter.get("roadmap") or [n["line"] for n in notes]
        sections.extend(f"{i}. {unnumber(item)}" for i, item in enumerate(roadmap, 1))
        sections += ["", "02  Current module | " + chapter["title"],
                     "Prerequisites | " + (chapter.get("prerequisites") or "Start with the definitions below."),
                     "Goal | " + (chapter.get("objective") or notes[0]["line"])]
    if level == "revision":
        sections.append("Exam revision | Attempt each check before reading its explanation. Revisit missed steps.")
    if not chapter.get("spec_id"):
        sections.append(chapter.get("module_origin") or "Generated draft. Check unfamiliar claims against your course material.")
    for i, item in enumerate(notes, 1):
        sections += ["", f"02.{i:02}  {item['line']}", item["explanation"]]
        for label,key in (("Example","example"),("Watch for","mistake")):
            if item.get(key):
                sections.append(label+" | "+item[key])
        if item.get("source") and item["source"] not in item["explanation"]:
            sections.append("Source | " + item["source"])
        sections.append("Check | " + item["check"])
    if chapter["flow"]:
        sections += ["", "03  Process diagram", " → ".join(chapter["flow"])]
    if ai:
        correct, total = 8, 10
        accuracy = Fraction(correct, total)
        sections += [
            "", "04  Worked example | Fruit photo classifier",
            "Stage                 Input                         Purpose",
            "Training             Labeled fruit photos       Fit a decision rule",
            "Validation          Separate labeled photos  Choose between candidate rules",
            "Testing               Unused labeled photos    Estimate performance after selection",
            "Suppose the model correctly identifies 5 of 6 bananas and 3 of 4 lemons.",
            f"Accuracy = (5 + 3) / (6 + 4) = {correct}/{total} = {float(accuracy)} = {int(100*accuracy)}%.",
            "Common mistake | Checking only accuracy can hide errors on a rare class.",
            "A classifier that always predicts banana gets 9 of 10 right when there is only one lemon. It misses every lemon.",
            "Try it | Sketch a balanced ten-photo test. How many correct predictions would always choosing banana give?",
            "Self-check | Five. Each class now has five examples.",
        ]
        if mixed:
            sections.append("Yaad rakho | Training aur test photos alag rakho. Har class ki galtiyan bhi dekho.")
    else:
        example = chapter.get("worked_example", "").strip()
        if example:
            # A generated exercise title sometimes occupies the solution field.
            outline = re.fullmatch(r"step-by-step (?:example|explanation)(?: of|:) [^.!?]*(?:[.!?]['\"]?)?", example, re.I)
            heading = "04  Practice idea" if outline and not chapter.get("example_result") else "04  Worked example"
            sections.extend(["", heading, example])
            sections.extend(f"{i}. {s}" for i,s in enumerate(chapter.get("solution_steps",[]),1))
            if chapter.get("example_result"):
                sections.append("Result | " + chapter["example_result"])
        if chapter.get("common_mistake"):
            sections.append("Common mistake | " + chapter["common_mistake"])
    if depth == "detailed":
        sections += ["", "Independent practice", *[f"{i}. {n['check']} Explain your reasoning and give a counterexample."
                                                  for i, n in enumerate(notes, 1)]]
    sections += ["", "05  Revision", *["• " + n["line"] for n in notes]]
    return "\n".join(sections)


async def prepare_lesson(teacher, request, source, language, level="introductory", depth="standard"):
    from app.cognition.live_notes import live_notes
    errors=[]
    def stage(name):
        mark(name)
        if callback := notebook_progress.get():
            callback(name, None)

    async def write(arg, inputs):
        try:
            return await checked(arg,inputs)
        except (ValueError,RuntimeError) as exc:
            errors.append(str(exc))
            raise

    async def checked(_, inputs):
        stage("Preparing the current module")
        result = await teacher.chapter_notes(request, source, language)
        if not result.get("clarification"):
            await asyncio.to_thread(check_reasoning,"\n".join([result.get("objective",""),result.get("worked_example",""),
                *result.get("solution_steps",[]), result.get("example_result",""),
                *(n["line"]+" "+n["explanation"] for n in result["notes"])]))
        stage("Checking the module")
        if not await asyncio.to_thread(validate,result):
            raise ValueError("This section failed validation. Retry or narrow the topic.")
        return result

    async def render(_, inputs):
        stage("Assembling notes")
        return await asyncio.to_thread(notebook_text,inputs["chapter"], level, depth)

    async def diagram(_, inputs):
        stage("Preparing the diagram")
        return await asyncio.to_thread(chapter_diagram, inputs["chapter"]["flow"])

    def empty(value):
        return value is None

    supervisor = Supervisor({
        "notebook": Worker(write, empty, lambda result:isinstance(result,dict), 130, "ollama"),
        "render": Worker(render, empty, lambda s: isinstance(s, str), 3),
        "diagram": Worker(diagram, empty, lambda s: isinstance(s, str), 10),
    })
    board = await supervisor.execute({
        "chapter": Task("notebook"),
        "text": Task("render", needs=("chapter",)),
        "diagram": Task("diagram", needs=("chapter",), required=False),
    })
    if not board.complete:
        if live_notes.get():
            if "timed_out" in board.status.values():
                raise TimeoutError
            raise RuntimeError(errors[0] if errors else "The notebook section was incomplete. Please retry.")
        raise RuntimeError("I couldn't prepare a complete, checked lesson. Please retry with a narrower topic.")
    return board.results["chapter"], board.results["text"], board.results.get("diagram", "")
