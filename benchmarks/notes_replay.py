"""Replay recorded model responses through current verification, without regenerating inference."""

import asyncio
import json
from dataclasses import asdict
from pathlib import Path

from app.cognition.classroom_v6 import Session, generate
from app.education.visual_notes import document, revision_index
from app.providers.desktop import LocalTeacher


async def run():
    for topic, name, size, instructions in (
        ("Water cycle", "notes-separated", 8, "8 sections with examples"),
        ("Plate tectonics", "notes-plates-final", 10, ""),
    ):
        teacher = LocalTeacher("qwen3:1.7b")
        base = Path("docs/test-runs") / name

        async def replay(messages, schema, directory=base):
            return (
                directory / ("raw.json" if "title" in schema["properties"] else "continuation.json")
            ).read_text(encoding="utf8")

        teacher.provider.answer = replay
        plan = Session("Demo", "Beginner", "Earth science", topic, instructions=instructions)
        pages, _ = await generate(plan, teacher, lambda *args: None)
        assert len(pages) == size
        assert all(p.example and p.mistake and p.question for p in pages)
        html = revision_index(pages) + "".join(
            f'<article id="concept-{i}">' + document(p, plan.mode) + "</article>"
            for i, p in enumerate(pages, 1)
        )
        if size == 10:
            assert "5 million meters" not in html and "3 cm per year" in html
        else:
            assert "directly into water vapour" in html
        (base / "checked.json").write_text(
            json.dumps([asdict(p) for p in pages], indent=2, ensure_ascii=False), encoding="utf8"
        )
        (base / "checked.html").write_text(
            '<!doctype html><meta charset="utf-8"><style>body{background:#101720;color:#eef2ff;font:17px/1.6 system-ui;max-width:800px;margin:auto}article{margin:60px 0}img{max-width:100%}</style>'
            + html,
            encoding="utf8",
        )
        print(topic, size, "checked")


if __name__ == "__main__":
    asyncio.run(run())
