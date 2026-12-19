"""Time explicit source-only lookups through the authenticated in-process API."""

import argparse
import asyncio
import json
import math
import os
import secrets
import statistics
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import fitz
import httpx

from app import main as api


PAGES = {
    "Field.pdf": [
        ("North pond", "depth|1.8 metres", "surface temperature|19 degrees Celsius", "pH|7.4"),
        ("Hill station", "rainfall|42 millimetres", "wind speed|15 kilometres per hour", "altitude|970 metres"),
        ("Oak plot", "canopy cover|73 percent", "sapling count|18", "soil moisture|28 percent"),
        ("River bend", "flow rate|21 litres per second", "turbidity|8 NTU", "width|6 metres"),
        ("South marsh", "salinity|4 parts per thousand", "reed height|127 centimetres", "bird count|23"),
    ],
    "Lab.pdf": [
        ("Blue cube", "mass|84 grams", "volume|70 cubic centimetres", "density|1.2 grams per cubic centimetre"),
        ("Glass lens", "focal length|20 centimetres", "diameter|38 millimetres", "power|5 dioptres"),
        ("Pendulum", "period|1.6 seconds", "string length|64 centimetres", "bob mass|32 grams"),
        ("Green resistor", "resistance|470 ohms", "voltage|4.7 volts", "current|10 milliamperes"),
        ("Seed culture", "germination rate|82 percent", "sample size|50", "incubation time|72 hours"),
    ],
}


def dataset():
    files, cases = {}, []
    for name, pages in PAGES.items():
        with fitz.open() as pdf:
            for number, (subject, *facts) in enumerate(pages, 1):
                lines = []
                for fact in facts:
                    property_name, value = fact.split("|")
                    sentence = f"The {subject.lower()} {property_name} was {value}."
                    lines.append(sentence)
                    question = f"What was the {property_name} of the {subject.lower()}?"
                    cases.append(("lookup", name, question, [(name, number, sentence)]))
                pdf.new_page().insert_text((45, 60), "\n".join(lines), fontsize=10)
            files[name] = pdf.tobytes()
    files["Archive.md"] = b"# Old survey\nThe north pond depth was 9 metres."
    files["Other.txt"] = b"The red cube mass was 98 grams."
    cases.extend([
        ("markdown", "Archive.md", "North pond depth?", [("Archive.md", 1, "The north pond depth was 9 metres.")]),
        ("text", "Other.txt", "What was the red cube mass?", [("Other.txt", 1, "The red cube mass was 98 grams.")]),
        ("follow_up", "Other.txt", "Where is that in my notes?", [("Other.txt", 1, "The red cube mass was 98 grams.")]),
        ("multi_page", "Field.pdf", "North pond depth; river bend width", cases[0][3] + cases[11][3]),
        ("missing", "Field.pdf", "North pond oxygen concentration?", []),
        ("conflict", "", "North pond depth?", []),
        ("isolation", "Lab.pdf", "Red cube mass?", []),
        ("ambiguous", "Lab.pdf", "What was the mass?", []),
        ("assumption", "Lab.pdf", "Why did the blue cube mass double?", []),
    ])
    return files, cases


async def run(path):
    files, cases = dataset()
    token = secrets.token_hex(24)
    rows = []
    with tempfile.TemporaryDirectory() as root, path.open("x", encoding="utf8") as log, (
        patch.dict(os.environ, GUTS_API_ACCOUNTS=json.dumps({"evaluation": token}))
    ), patch.object(api.config, "data_dir", Path(root)):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=api.app), base_url="http://test",
                                     headers={"Authorization": "Bearer " + token}) as client:
            for name, content in files.items():
                result = await client.post("/api/v1/documents", files={"file": (name, content)})
                result.raise_for_status()
                print(result.json(), flush=True)
            previous = None
            for kind, document, question, expected in cases:
                row = dict(kind=kind, document=document, question=question, expected=expected,
                           prompt_ms=None, model_load_ms=None, mode="extractive", correct=False)
                body = dict(question=question, document=document, document_only=True)
                if kind == "follow_up":
                    body["follow_up_to"] = previous

                def timed(function, key):
                    def wrapper(*args):
                        start = time.perf_counter()
                        try:
                            return function(*args)
                        finally:
                            row[key] = (time.perf_counter() - start) * 1000
                            if key == "match_ms":
                                row["retrieval_complete_ms"] = (time.perf_counter() - submitted) * 1000
                    return wrapper

                with patch.object(api, "match_excerpts", timed(api.match_excerpts, "match_ms")), (
                    patch.object(api, "render_excerpts", timed(api.render_excerpts, "citation_render_ms"))
                ):
                    submitted = start = time.perf_counter()
                    try:
                        result = await client.post("/api/v1/chat", json=body)
                        row["complete_ms"] = (time.perf_counter() - start) * 1000
                        result.raise_for_status()
                        item = result.json()
                        previous = item["request_id"]
                        actual = [(s["title"], s["page"], s["body"]) for s in item["sources"]]
                        answer = item["answer"]
                        row.update(answer=answer, retrieved=actual, first_meaningful_ms=row["complete_ms"])
                        row["citation_correct"] = actual == expected
                        if expected:
                            target = "\n".join(f"[{i}] {s[2]}" for i, s in enumerate(expected, 1))
                            row["answer_correct"] = answer == target
                        else:
                            prefix = "Please specify" if kind in ("conflict", "ambiguous") else "I couldn't find"
                            row["answer_correct"] = answer.startswith(prefix)
                        row["correct"] = row["citation_correct"] and row["answer_correct"]
                    except Exception as exc:
                        row.update(error=type(exc).__name__, detail=str(exc), complete_ms=(time.perf_counter()-start)*1000)
                log.write(json.dumps(row) + "\n")
                log.flush()
                rows.append(row)
    for answerable in (True, False):
        subset = [r for r in rows if bool(r["expected"]) == answerable]
        values = sorted(r["complete_ms"] for r in subset if r["correct"])
        print("answers" if answerable else "controls", len(values), "/", len(subset))
        if values:
            print("median / p95 ms", statistics.median(values), values[math.ceil(len(values)*.95)-1])
    if not all(r["correct"] for r in rows):
        raise SystemExit("One or more grounding cases failed. Inspect the saved rows.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    asyncio.run(run(parser.parse_args().output))
