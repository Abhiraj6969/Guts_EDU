"""Compare local delivery with the sentence held constant."""

import io
import json
import wave
from pathlib import Path
from time import perf_counter

from app.cognition.guts_tutor import DELIVERY
from app.voice.synthesis import Synthesizer


def run():
    root = Path("docs/test-runs/ml-delivery")
    root.mkdir(exist_ok=True)
    synth = Synthesizer("data/voices")
    phrase = "पाँच घंटे पर सत्तर marks थे। अब एक घंटा और जोड़कर देखो।"
    results = {}
    for mode in DELIVERY:
        start = perf_counter()
        clip = synth.wav(phrase, delivery=mode)
        elapsed = perf_counter() - start
        with wave.open(io.BytesIO(clip)) as w:
            duration = w.getnframes() / w.getframerate()
            assert duration > 0 and any(w.readframes(w.getnframes()))
        results[mode] = {"duration": duration, "render": elapsed}
        (root / f"{mode}.wav").write_bytes(clip)
    (root / "results.json").write_text(
        json.dumps({"phrase": phrase, "timings": results}, indent=2), encoding="utf8"
    )
    print(results)
    assert results["patient"]["duration"] > results["bright"]["duration"]


if __name__ == "__main__":
    run()
