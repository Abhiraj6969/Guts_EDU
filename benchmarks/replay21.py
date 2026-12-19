"""Replay frozen development transcripts, drafts and generated turns without inference."""
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

from app.cognition.notebook import Notebook, review_notebook, check_draft
from app.providers.desktop import LocalTeacher
from benchmarks.multilingual21 import check


async def replay(root):
    def records(name):
        return [json.loads(line) for line in (root/name).read_text(encoding="utf8").splitlines()]

    for row in records("i21-language/rows.jsonl"):
        if row["split"] == "development":
            yield dict(kind="route", language=row["language"], sha256=row["sha256"],
                       typed=check(row,row["reference"]),speech=check(row,row["asr"]))
    for run in ("i21","i21-context"):
        for raw in records(run+"-drafts.jsonl"):
            result = dict(kind="draft",run=run)
            try:
                book = Notebook.model_validate_json(raw)
                result.update(title=book.title)
                review_notebook(book,book.title,"English")
                check_draft(book)
                result.update(worked_example=book.worked_example)
            except ValueError as exc:
                result.update(error=str(exc))
            yield result

        teacher = LocalTeacher("qwen3:1.7b")
        for row in records(run+"-guarded.jsonl"):
            if row["kind"]=="module":
                teacher.history.clear()
                continue
            async def stream(messages):
                yield row["reply"]
            teacher.provider = SimpleNamespace(stream=stream,latency={})
            result = await teacher.ask_text("Teach "+row["topic"],row["question"])
            yield dict(kind="answer",run=run,topic=row["topic"],reply=result,
                       changed=result!=row["reply"],metrics=teacher.provider.latency)


async def run(root):
    with (root/"i21-offline2.jsonl").open("x",encoding="utf8") as output:
        async for row in replay(root):
            print(json.dumps(row),file=output)


if __name__=="__main__":
    asyncio.run(run(Path("docs/test-runs")))
