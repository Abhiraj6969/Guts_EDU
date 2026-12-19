"""Exercise the installed model, chapter schema and conversation history on a local lesson."""

import asyncio
import json

from app.providers.desktop import LocalTeacher
from core.config import AppConfig


async def run():
    teacher = LocalTeacher(AppConfig.load().local_model)
    source = "[1] Classroom experiment / page 1\nThe beaker holds 240 millilitres of water. The measuring cylinder holds 60 millilitres."
    result = await teacher.chapter_notes("Comparing the classroom volumes", source, "English")
    print(
        json.dumps(
            {
                "title": result["title"],
                "note_count": len(result["notes"]),
                "used_excerpt_fallback": result["title"].endswith("(source excerpts)"),
                "clarification": result["clarification"],
                "has_checks": all(n["check"] for n in result["notes"]),
            },
            ensure_ascii=True,
        ),
        flush=True,
    )
    one = await teacher.ask_text(
        "Use brief answers. Use the provided measurements.",
        "My beaker holds 240 millilitres of water. Remember the measurement.",
    )
    two = await teacher.ask_text(
        "Use brief answers. Use the provided measurements.", "How many millilitres is half of that?"
    )
    print(json.dumps({"first": one, "followup": two, "expected_value_present": "120" in two}), flush=True)


if __name__ == "__main__":
    asyncio.run(run())
