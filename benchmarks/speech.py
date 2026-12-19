"""Measure local recognition using repeatable synthesized speech, without recording a microphone."""

import json
import os
import re
import sys
import time

from app.voice.local import Recognizer
from app.voice.synthesis import Synthesizer
from core.config import get_data_dir


def words(s):
    return re.sub(r"[^\w\s\u0900-\u097f]", "", s.casefold().replace("\u0964", "")).split()


def wer(reference, actual):
    a, b = words(reference), words(actual)
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            new.append(min(new[-1] + 1, row[j] + 1, row[j - 1] + (x != y)))
        row = new
    return row[-1] / len(a)


if __name__ == "__main__":
    synth = Synthesizer(get_data_dir() / "voices")
    samples = [
        "Water expands when it freezes.",
        "बर्फ पानी पर क्यों तैरती है?",
        "इस example में gravity कैसे काम करती है?",
    ]
    recordings = []
    for sentence in samples:
        start = time.perf_counter()
        audio = synth.wav(sentence)
        recordings.append((sentence, audio, time.perf_counter() - start))
    for model in sys.argv[1:] or ("tiny", "base"):
        os.environ["GUTS_WHISPER_MODEL"] = model
        listener = Recognizer()
        for sentence, audio, synthesis_time in recordings:
            generated = time.perf_counter()
            transcript = listener.transcribe(audio, "hi" if re.search(r"[\u0900-\u097f]", sentence) else None)
            print(
                json.dumps(
                    {
                        "model": model,
                        "reference": sentence,
                        "hypothesis": transcript,
                        "synthesis_s": synthesis_time,
                        "recognition_s": time.perf_counter() - generated,
                        "wer": wer(sentence, transcript),
                    }
                ),
                flush=True,
            )
