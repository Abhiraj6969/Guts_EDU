"""Inspect synthetic notebook drafts and guarded answers locally."""
import asyncio
import json
import sys
from pathlib import Path
from unittest.mock import patch

from app.providers.local import Ollama
from benchmarks import beta21


async def main(prefix):
    original = Ollama.answer
    with Path(prefix + "-drafts.jsonl").open("x", encoding="utf8") as log:
        async def capture(self, messages, schema=None):
            result = await original(self, messages, schema)
            if schema and "worked_example" in schema.get("properties", {}):
                print(json.dumps(result), file=log, flush=True)
            return result

        topics = [beta21.TOPICS[i] for i in (1, 2, 4)]
        with patch.object(Ollama, "answer", capture), patch.object(beta21, "TOPICS", topics):
            await beta21.run(Path(prefix + "-guarded.jsonl"))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
