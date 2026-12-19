"""Score top-source retrieval on a fixed bilingual, three-section lesson."""

import asyncio
import json
import os
import secrets
import tempfile
from pathlib import Path

import httpx

from app import main as api

LESSONS = {
    "Density": "The blue wooden cube has a density of 620 kilograms per cubic metre.",
    "Optics": "The classroom lens has a focal length of 14 centimetres.",
    "Electricity": "The green resistor in this experiment has a resistance of 470 ohms.",
}
QUESTIONS = [
    ("What is the density of the wooden cube?", "Density", "620"),
    ("नीले लकड़ी के घन का घनत्व कितना है?", "Density", "620"),
    ("How much resistance does the green component have?", "Electricity", "470"),
    ("Lens ki focal length kitni hai?", "Optics", "14"),
]


async def run():
    token = secrets.token_hex(24)
    os.environ["GUTS_API_ACCOUNTS"] = json.dumps({"evaluation": token})
    with tempfile.TemporaryDirectory() as folder:
        api.config.data_dir = Path(folder)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api.app),
            base_url="http://test",
            headers={"Authorization": "Bearer " + token},
        ) as client:
            document = "\n".join(f"# {title}\n{text}" for title, text in LESSONS.items())
            res = await client.post("/api/v1/documents", files={"file": ("Lab.md", document.encode())})
            res.raise_for_status()
            print(json.dumps(res.json()), flush=True)
            for query, section, number in QUESTIONS:
                res = await client.post("/api/v1/chat", json={"question": query})
                res.raise_for_status()
                item = res.json()
                sources = item["sources"]
                print(
                    json.dumps(
                        {
                            "question": query,
                            "expected_section": section,
                            "top_source_matches": bool(sources and sources[0]["section"] == section),
                            "expected_number_in_answer": number in item["answer"],
                            "answer": item["answer"],
                        }
                    ),
                    flush=True,
                )


if __name__ == "__main__":
    asyncio.run(run())
