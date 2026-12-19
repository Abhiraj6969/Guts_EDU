"""Matched, public prompts only. Run before and after the speech changes."""

import io
import json
import sys
import time
import wave
from pathlib import Path

from app.voice.synthesis import Synthesizer

PROMPTS = [
    "Samajh aaya? Ya ek aur example dekhein?",
    "Kya aap apna password sabko denge? Nahi, sirf aapko pata hona chahiye.",
    "A neural network learns from examples.",
    "एक बार फिर सोचिए। क्या बदल गया?",
    "Agar x² = 9, toh x ki value kya ho sakti hai?",
    "CPU aur RAM mein kya farak hai?",
    "Ruko, pehle ek chhota example lete hain.",
    "Aap ek photo share kar rahe hain. Kya usmein kisi aur ki private information hai?",
]
if __name__ == "__main__":
    folder = Path("docs/test-runs/v65-audio") / sys.argv[1]
    folder.mkdir(parents=True, exist_ok=False)
    voice = Synthesizer("data/voices")
    for i, prompt in enumerate(PROMPTS):
        start = time.perf_counter()
        clip = voice.wav(prompt)
        elapsed = time.perf_counter() - start
        with wave.open(io.BytesIO(clip)) as w:
            duration = w.getnframes() / w.getframerate()
            assert duration > 0 and any(w.readframes(w.getnframes()))
        (folder / f"{i}.wav").write_bytes(clip)
        with (folder / "results.jsonl").open("a", encoding="utf8") as f:
            print(
                json.dumps(
                    {"prompt": prompt, "voice": voice.loaded, "seconds": elapsed, "duration": duration}
                ),
                file=f,
            )
