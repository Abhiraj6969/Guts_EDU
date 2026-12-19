"""Validate short-form Hindi decoding on exactly the same development WAVs."""
import hashlib
import json
import time
from pathlib import Path

from app.voice.local import Recognizer, UncertainSpeech
from benchmarks.multilingual21 import check


def run(folder):
    rows = json.loads((folder.parent/"i21-language/manifest.json").read_text(encoding="utf8"))
    base = Recognizer()
    with (folder/"bounded.jsonl").open("x",encoding="utf8") as output:
        for line in (folder/"results.jsonl").read_text(encoding="utf8").splitlines():
            before = json.loads(line)
            if before["mode"] != "current":
                continue
            i = before["i"]
            audio = (folder/f"{i}.wav").read_bytes()
            assert hashlib.sha256(audio).hexdigest() == before["sha256"]
            start = time.perf_counter()
            try:
                text = base.transcribe(audio, "hi")
            except UncertainSpeech:
                text = ""
            print(json.dumps(dict(i=i, seconds=time.perf_counter()-start, text=text,
                                  **check(rows[i],text))),file=output,flush=True)


if __name__=="__main__":
    run(Path("docs/test-runs/i21-hindi"))
