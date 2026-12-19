"""Replay captured first pages only. Does not measure fresh generation."""
import asyncio
import json
from pathlib import Path
from unittest.mock import patch

from app.cognition.classroom_v6 import Session, generate


async def run(root):
    with (root/"v6-reviewed.jsonl").open("x",encoding="utf8") as log:
        for line in (root/"v6-subjects.jsonl").read_text().splitlines():
            item=json.loads(line)
            topic=item["topic"]
            page=item["first"]
            steps=page["example"].splitlines()
            chapter=dict(title=topic,worked_example=steps[0],solution_steps=steps[1:-1],
                         example_result=steps[-1],notes=[dict(line=page["definition"],
                         explanation=page["explanation"],check=page["question"])])
            with patch("app.cognition.classroom_v6.prepare_lesson",return_value=(chapter,"","")):
                try:
                    pages,_=await generate(Session("Sample","Beginner",topic,topic),None,lambda *_:None)
                    result=dict(topic=topic,example=pages[0].example)
                except ValueError as exc:
                    result=dict(topic=topic,rejected=str(exc))
            print(json.dumps(result),file=log)


if __name__=="__main__":
    asyncio.run(run(Path("docs/test-runs")))
