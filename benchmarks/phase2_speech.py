"""Synthetic, matched speech probes. Never open a microphone or contact a provider."""
import json
import os
from pathlib import Path
import re
import sys
import time

from app.cognition.study_intent import learning_goal, ConversationWindow
from app.voice.local import Recognizer, UncertainSpeech
from app.voice.synthesis import Synthesizer
from benchmarks.speech import wer
from core.config import get_data_dir


CASES = [
    ("I want to learn AI.", "Artificial Intelligence", "ai|artificial intelligence", "English"),
    ("Mujhe artificial intelligence basic se seekhna hai, mujhe iske baare mein kuch nahi pata.",
     "Artificial Intelligence", "artificial intelligence|आर्टिफिशियल इंटेलिजेंस", "Hinglish"),
    ("Mujhe calculus basic se padhna hai.", "calculus", "calculus|कैलकुलस", "Hinglish"),
    ("Mujhe machine learning padhni hai.", "machine learning", "machine learning|मशीन लर्निंग", "Hinglish"),
    ("मुझे एआई सीखना है।", "Artificial Intelligence", "ai|एआई|ए आई", "Hindi"),
    ("Can you teach me Java?", "Java", "java", "English"),
]


def score(text, subject, anchor, language):
    goal = learning_goal(text)
    clarify = not text or ConversationWindow().clarify_spoken_goal(text)
    preserved = (bool(re.search("[अ-ह]", text)) if language == "Hindi" else
                 bool(re.search(r"\b(hai|mujhe|mein|se)\b|मुझे|है", text, re.I)) if language == "Hinglish"
                 else bool(re.search(r"\b(learn|teach)\b", text, re.I)))
    return dict(intent=bool(goal and goal.subject.casefold() == subject.casefold() and preserved),
                clarify=clarify, keyword=any(term in re.findall("[a-z]+", text.casefold()) if term == "ai"
                else term in text.casefold() for term in anchor.split("|")), language_cue=preserved)


def run(folder):
    folder.mkdir(exist_ok=False)
    synth = Synthesizer(get_data_dir() / "voices")
    for i, (reference, *_) in enumerate(CASES):
        (folder / f"{i}.wav").write_bytes(synth.wav(reference))
    with (folder / "results.jsonl").open("x", encoding="utf8") as f:
        for model, hints in (("base", ()), ("base", ("learn", "study", "seekhna", "padhna")),
                             ("small", ())):
            os.environ["GUTS_WHISPER_MODEL"] = model
            recognizer = Recognizer()
            for i, (reference, subject, anchor, language) in enumerate(CASES):
                audio = (folder / f"{i}.wav").read_bytes()
                start = time.perf_counter()
                error = None
                try:
                    text = recognizer.transcribe(audio, "mixed", hints)
                except (UncertainSpeech, RuntimeError) as exc:
                    error, text = type(exc).__name__, ""
                elapsed = time.perf_counter() - start
                print(json.dumps(dict(model=model, hints=hints, index=i, reference=reference,
                    language=language, text=text, error=error, elapsed=elapsed, wer=wer(reference,text),
                    **score(text,subject,anchor,language))), file=f, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
