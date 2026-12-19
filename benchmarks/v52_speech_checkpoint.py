"""Paired rerun of Sam's three synthetic probes on already-installed CPU INT8 models."""

import json
import os
import time
from pathlib import Path

from app.voice.local import Recognizer, UncertainSpeech
from app.voice.synthesis import Synthesizer
from benchmarks.speech import wer


def run():
    root = Path(__file__).resolve().parents[1]
    cases = json.loads((root / "docs/test-runs/neural-networks-10min/speech.json").read_text(encoding="utf8"))
    synth = Synthesizer(root / "data/voices")
    clips = [synth.wav(row["reference"]) for row in cases]
    if not all(clips):
        raise RuntimeError("Local synthesis assets unavailable")
    for model in ("base", "small"):
        os.environ["GUTS_WHISPER_MODEL"] = model
        listener = Recognizer()
        for row, clip in zip(cases, clips, strict=True):
            start = time.perf_counter()
            try:
                transcript = listener.transcribe(
                    clip, row["language"], ("neural network", "weight", "training")
                )
                status = "transcribed" if transcript else "empty"
            except UncertainSpeech:
                transcript = ""
                status = "clarification"
            print(
                json.dumps(
                    dict(
                        model=model,
                        language=row["language"],
                        reference=row["reference"],
                        transcript=transcript,
                        status=status,
                        seconds=round(time.perf_counter() - start, 2),
                        wer=wer(row["reference"], transcript),
                    )
                ),
                flush=True,
            )


if __name__ == "__main__":
    run()
