"""Synthetic intent probes, three independently worded forms per language and intent."""

import argparse
import io
import json
import os
from pathlib import Path
import re
import time
import wave
from statistics import median

import numpy as np
from app.voice.local import Recognizer, UncertainSpeech
from app.voice.synthesis import Synthesizer
from benchmarks.speech import wer

# Exact target intents and accepted lexical anchors are fixed before recognition.
CASES = [
    (
        "input",
        "input|इनपुट",
        "What is an input?|Give an example of an input.|I meant an input, not a weight.",
        "इनपुट क्या है?|इनपुट का एक उदाहरण दो।|मेरा मतलब इनपुट था।",
        "एक input क्या होता है?|input का example बताओ।|नहीं, मेरा मतलब input था।",
    ),
    (
        "weight",
        "weight|वेट|भार",
        "Explain a weight.|What does a weight change?|Wait, explain the weight again.",
        "भार का मतलब क्या है?|भार का असर बताओ।|रुको, भार फिर समझाओ।",
        "इस example में weight क्या करता है?|weight कैसे काम करता है?|रुको, weight फिर समझाओ।",
    ),
    (
        "bias",
        "bias|बायस",
        "What is bias?|How does bias change the sum?|Explain the bias again.",
        "बायस क्या है?|बायस जोड़ने से क्या होता है?|बायस को दोबारा समझाओ।",
        "bias क्या है?|bias जोड़ने का effect बताओ।|रुको, bias फिर समझाओ।",
    ),
    (
        "training",
        "train|प्रशिक्षण|ट्रेन",
        "What is training?|Which data trains the network?|Explain training in simple words.",
        "प्रशिक्षण क्या है?|प्रशिक्षण में क्या बदलता है?|प्रशिक्षण आसान भाषा में बताओ।",
        "training क्या है?|training में क्या बदलता है?|रुको, training को आसान शब्दों में बताओ।",
    ),
    (
        "test",
        "test|परीक्षण|टेस्ट",
        "What is a test set?|Why use test examples?|I meant testing, not training.",
        "परीक्षण कैसे करते हैं?|परीक्षण के उदाहरण अलग क्यों हैं?|मेरा मतलब परीक्षण था।",
        "test set क्या है?|test examples अलग क्यों हैं?|नहीं, मेरा मतलब testing था।",
    ),
    (
        "density",
        "density|घनत्व|डेंसिटी",
        "What is density?|Explain density with water.|How do I calculate density?",
        "घनत्व क्या है?|घनत्व का उदाहरण दो।|घनत्व कैसे निकालूँ?",
        "density क्या है?|पानी से density समझाओ।|density कैसे calculate करूँ?",
    ),
    (
        "loop",
        "loop|लूप",
        "What is a loop?|Give a loop example.|Repeat the loop explanation.",
        "लूप क्या है?|लूप का उदाहरण दो।|लूप दोबारा समझाओ।",
        "loop क्या है?|loop का example दो।|रुको, loop फिर समझाओ।",
    ),
    (
        "timer",
        "time|टाइम|समय",
        "How much time remains?|Read the timer.|Tell me the remaining time.",
        "कितना समय बचा है?|समय बताओ।|बचा हुआ समय बताओ।",
        "कितना time बचा है?|timer पढ़ो।|remaining time बताओ।",
    ),
    (
        "pause",
        "pause|रोक|पॉज़",
        "Pause the lesson.|Please pause teaching.|Wait, pause for now.",
        "पाठ रोक दो।|अभी पढ़ाना रोक दो।|रुको, पाठ रोक दो।",
        "lesson को pause करो।|teaching रोक दो।|रुको, अभी pause करो।",
    ),
    (
        "quiz",
        "quiz|प्रश्न|क्विज़|सवाल",
        "Start a quiz.|Give me a short quiz.|Can we do a quiz now?",
        "एक प्रश्न पूछो।|छोटा सवाल दो।|अब एक प्रश्न करो।",
        "quiz शुरू करो।|एक छोटा quiz दो।|अब एक सवाल पूछो।",
    ),
]


def alter(wav, variant):
    with wave.open(io.BytesIO(wav)) as src:
        params = src.getparams()
        data = np.frombuffer(src.readframes(src.getnframes()), dtype="<i2").astype(float)
    if variant == 1:
        cut = len(data) // 2
        data = np.concatenate([data[:cut], np.zeros(params.framerate // 6), data[cut:]])
    if variant == 2:
        noise = np.random.default_rng(52).normal(size=len(data))
        data += noise * max(1, np.sqrt(np.mean(data**2)) * 0.06)
    out = io.BytesIO()
    with wave.open(out, "wb") as target:
        target.setparams(params)
        target.writeframes(data.clip(-32768, 32767).astype("<i2").tobytes())
    return out.getvalue()


def run(destination, previous=None):
    """Write a fresh shard, skipping validated cases already measured in a prior shard."""
    expected = {(model, lang, intent, variant): ref
                for model in ("base", "small")
                for intent, _, en, hi, mixed in CASES
                for lang, texts in zip(("en","hi","mixed"), (en,hi,mixed))
                for variant, ref in enumerate(texts.split("|"))}
    completed = set()
    if previous is not None:
        for line in previous.read_text(encoding="utf8").splitlines():
            row = json.loads(line)
            key = (row["model"],row["language"],row["intent"],row["variant"])
            if key in completed or expected.get(key) != row["reference"] or "recognition_s" not in row:
                raise ValueError(f"Incompatible or duplicate prior result: {key}")
            completed.add(key)
    synth = Synthesizer(Path(__file__).resolve().parents[1] / "data/voices")
    clips = []
    for intent, anchors, en, hi, mixed in CASES:
        for lang, texts in zip(("en", "hi", "mixed"), (en, hi, mixed)):
            for index, ref in enumerate(texts.split("|")):
                if all((model,lang,intent,index) in completed for model in ("base","small")):
                    continue
                clips.append((intent, anchors, lang, index, ref, alter(synth.wav(ref), index)))
    with destination.open("x", encoding="utf8") as f:
        for model in ("base", "small"):
            os.environ["GUTS_WHISPER_MODEL"] = model
            listener = Recognizer()
            for intent, anchors, lang, index, ref, clip in clips:
                if (model,lang,intent,index) in completed:
                    continue
                start = time.perf_counter()
                try:
                    hyp = listener.transcribe(
                        clip, lang, ("neural network", "input", "weight", "bias", "training", "test set")
                    )
                    status = "transcribed" if hyp else "empty"
                except UncertainSpeech:
                    hyp = ""
                    status = "clarification"
                row = dict(
                    model=model,
                    language=lang,
                    intent=intent,
                    variant=index,
                    reference=ref,
                    hypothesis=hyp,
                    status=status,
                    intent_anchor_present=bool(re.search(anchors, hyp, re.I)),
                    wer=wer(ref, hyp),
                    recognition_s=round(time.perf_counter() - start, 3),
                )
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()


def summarize(paths):
    expected={(model,lang,intent,i):ref for model in ("base","small")
              for intent,_,en,hi,mixed in CASES
              for lang,texts in zip(("en","hi","mixed"),(en,hi,mixed))
              for i,ref in enumerate(texts.split("|"))}
    groups={}
    for path in paths:
        for line in path.read_text(encoding="utf8").splitlines():
            row=json.loads(line)
            key=tuple(row[k] for k in ("model","language","intent","variant"))
            if expected.pop(key,None)!=row["reference"]:
                raise ValueError(f"Duplicate or incompatible case {key}")
            groups.setdefault(key[:2],[]).append(row)
    if expected:
        raise ValueError(f"{len(expected)} cases missing")
    return [{"model":m,"language":l,"n":len(rows),"mean_utterance_wer":round(sum(r["wer"] for r in rows)/len(rows),3),
             "intent_anchor_hits":sum(r["intent_anchor_present"] for r in rows),
             "clarifications":sum(r["status"]=="clarification" for r in rows),
             "median_s":median(r["recognition_s"] for r in rows)}
            for (m,l),rows in sorted(groups.items())]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    parser.add_argument("--previous",type=Path)
    parser.add_argument("--summarize",nargs="+",type=Path,metavar="INPUT")
    args = parser.parse_args()
    if args.summarize:
        with args.destination.open("x",encoding="utf8") as out:
            json.dump(summarize(args.summarize),out,indent=2)
    else:
        run(args.destination,args.previous)
