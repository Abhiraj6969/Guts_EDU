"""Reuse baseline audio verbatim, then score new synthetic probes separately."""
from benchmarks.phase2_speech import CASES, score, wer
from app.cognition.study_intent import learning_goal
from app.voice.local import Recognizer
from app.voice.synthesis import Synthesizer
from core.config import get_data_dir
from pathlib import Path
import json
import time
import sys


def run(path):
    recognizer = Recognizer()
    synth = Synthesizer(get_data_dir() / "voices")
    new = [("Mujhe astronomy padhni hai.", "astronomy", "astronomy", "Hinglish"),
           ("Mujhe economics basic se seekhna hai.", "economics", "economics", "Hinglish"),
           ("Mujhe data science padhna hai.", "data science", "data science", "Hinglish"),
           ("Mujhe physics nahi padhni hai.", "", "physics", "negative"),
           ("How much pressure is too high?", "", "pressure", "negative")]
    with path.open("x", encoding="utf8") as log:
        for i, (ref, expected, keywords, language) in enumerate(CASES+new):
            saved = i < len(CASES)
            audio = (Path("docs/test-runs/phase2-asr")/f"{i}.wav").read_bytes() if saved else synth.wav(ref)
            start = time.perf_counter()
            try:
                text = recognizer.transcribe(audio,"mixed")
            except RuntimeError:
                text = ""
            goal = learning_goal(text)
            print(json.dumps(dict(saved=saved, ref=ref, text=text, language=language,
                                  goal=goal.subject if goal else None,
                                  seconds=time.perf_counter()-start, wer=wer(ref,text),
                                  **score(text,expected,keywords,language))), file=log,flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
