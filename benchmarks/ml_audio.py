"""Local synthesis of public teaching lines only."""

import io
import json
import sys
import time
import wave
from pathlib import Path

from app.education.ml_course import QUESTIONS, segments
from app.voice.synthesis import Synthesizer
from app.voice.teaching import plan


def cases():
    return (
        [s for i in range(1, 6) for s in segments(i, "Hinglish")]
        + [q[1] for q in QUESTIONS]
        + [
            "Machine Learning में examples से सीखते हैं।",
            "Python में Fit क्या करता है?",
            "क्या label और feature एक ही चीज़ हैं?",
            "Training में model को data मिलता है।",
            "Predict करने से training नहीं होती।",
            "Graph पर hours कहाँ दिखते हैं?",
            "क्या model हर बार सही prediction करता है?",
            "एक नया example देखते हैं।",
            "क्या तुम्हें model का output समझ आया?",
            "Input बदलने से prediction बदल सकता है।",
        ]
    )


if __name__ == "__main__":
    d = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/test-runs/ml-audio")
    d.mkdir(exist_ok=True)
    s = Synthesizer("data/voices")
    with (d / "samples.jsonl").open("w", encoding="utf8") as out:
        for i, line in enumerate(cases(), 1):
            start = time.perf_counter()
            clip = s.wav(line)
            elapsed = time.perf_counter() - start
            with wave.open(io.BytesIO(clip)) as w:
                duration = w.getnframes() / w.getframerate()
                assert any(w.readframes(w.getnframes()))
            (d / f"{i:02}.wav").write_bytes(clip)
            print(
                json.dumps(
                    {
                        "i": i,
                        "caption": line,
                        "spoken": plan(line).text,
                        "seconds": elapsed,
                        "duration": duration,
                        "wpm": 60 * len(line.split()) / duration,
                        "voice": s.loaded,
                    }
                ),
                file=out,
                flush=True,
            )
