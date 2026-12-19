"""Replay the recorded classroom through the current tutor and validate stored drafts."""
import ast
import asyncio
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace

from app.cognition.notebook import Notebook, review_notebook, check_draft, python_starter
from app.cognition.lesson_plan import validate
from core.ai_manager import AIManager


async def run(output):
    root = Path("docs/test-runs")
    tutor = AIManager(SimpleNamespace(text_provider="ollama"), None, None, None, None)
    tutor.lesson_topic = "neural-networks"
    tutor.reset_dialogue()
    profile = SimpleNamespace(language="English")
    tutor.dialogue.answer = "A weight scales one input's contribution."
    results = []
    questions = [line[5:] for line in (root/"i20-classroom/conversation.txt").read_text(encoding="utf8").splitlines()
                 if line.startswith("You: ") and any(term in line for term in
                    ("what does weight do", "difference between training", "memorizes every answer"))]
    assert len(questions)==3
    for q in questions:
        start=time.perf_counter()
        _, reply = await tutor.text(profile,q,"Generalization means performing well on unseen examples.")
        results.append(dict(question=q, answer=reply, seconds=time.perf_counter()-start))
    assert "negative" in results[0]["answer"].lower()
    assert "held-out" in results[1]["answer"]
    assert "can memorize" in results[2]["answer"] and "unseen" in results[2]["answer"]
    ast.parse(python_starter()["worked_example"].split("order.\n")[1].split("\nPython computes")[0])
    for line in (root/"i20-runtime.jsonl").read_text().splitlines():
        row=json.loads(line)
        if "chapter" not in row:
            continue
        book=Notebook.model_validate(row["chapter"])
        review_notebook(book,row["topic"],"English")
        check_draft(book)
        assert validate(book.model_dump())
        if "Python" in row["topic"]:
            ast.parse(book.worked_example)
        if "optics" in row["topic"]:
            assert "22.1" in book.worked_example
            assert any("converges" in note.line for note in book.notes)
        results.append(book.model_dump())
    assert len(results)==5
    output.write_text(json.dumps(results,indent=2), encoding="utf8")


if __name__ == "__main__":
    asyncio.run(run(Path(sys.argv[1])))
