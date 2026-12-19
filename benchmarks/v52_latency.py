"""Timestamp 100 local requests. Record applicable stages only; audio ends at the WAV boundary."""

import argparse
import asyncio
import json
import math
import statistics
import time
from pathlib import Path
import httpx

from app.cognition.router import DynamicCognitiveRouter
from app.education.assessment import QuestionAwareAssessmentEngine
from app.education.verified_lessons import NN
from app.providers.desktop import LocalTeacher
from app.verification.math import calculate
from app.voice.synthesis import Synthesizer
from app.retrieval.documents import retrieve
from app.retrieval.evidence import check_citations
from app.providers.runtime import BASE
from benchmarks.residency import inventory


async def run(path, model):
    async with httpx.AsyncClient(base_url=BASE, timeout=5, trust_env=False) as client:
        await measure(path, model, client)


async def snapshot(client):
    try:
        return await inventory(client)
    except httpx.HTTPError as error:
        return {"error": type(error).__name__}


async def measure(path, model, client):
    router = DynamicCognitiveRouter()
    engine = QuestionAwareAssessmentEngine(NN, "perf")
    teacher = LocalTeacher(model)
    synth = Synthesizer(Path("data/voices"))
    passage = {
        "title": "Introduction",
        "page": 1,
        "section": "Inputs",
        "body": "An input is a measured feature. A weight scales one input.",
        "vector": None,
    }
    rows = []
    with path.open("x", encoding="utf8") as output:
        for i in range(100):
            kind = ("known", "math", "rubric", "generated", "grounded")[i % 5]
            sample = {"index": i, "kind": kind, "model": model, "before": await snapshot(client)}
            sample["submitted_ns"] = time.monotonic_ns()
            now = lambda: round((time.monotonic_ns() - sample["submitted_ns"]) / 1e6, 2)
            audio = None

            async def render(sentence):
                clip = await asyncio.to_thread(synth.wav, sentence)
                if clip:
                    sample["first_audio_ms"] = now()

            def sentence(text):
                nonlocal audio
                if audio is None and text.strip():
                    audio = asyncio.create_task(render(text))

            def visible(text):
                if text.strip() and "first_visible_ms" not in sample:
                    sample["first_visible_ms"] = now()

            teacher.on_partial = visible
            teacher.on_sentence = sentence
            if kind == "known":
                reply = router.route(
                    ("Hello", "Good morning, GUTS!", "Tell me a joke", "What is density?")[i // 5 % 4]
                ).reply
            elif kind == "math":
                reply = calculate(f"{i + 1}*2+1")
            elif kind == "rubric":
                c = NN.concepts[i // 5 % len(NN.concepts)]
                reply = engine.assess(c.question, c.alternatives[0]).feedback
            else:
                c = NN.concepts[i // 5 % len(NN.concepts)]
                prompt = "Answer the student in one short English sentence."
                if kind == "grounded":
                    refs = await asyncio.to_thread(retrieve, [passage], c.question)
                    sample["retrieval_complete_ms"] = now()
                    prompt += " Reference: " + " ".join(s["body"] for s in refs)
                dispatch = now()
                teacher.history.clear()
                sample["prompt_ready_ms"] = dispatch
                sample["question"] = c.question
                try:
                    reply = await teacher.ask_text(prompt, c.question)
                except RuntimeError as exc:
                    sample["error"] = str(exc)
                    sample["failed_ms"] = now()
                    if audio:
                        await audio
                    sample["after"] = await snapshot(client)
                    rows.append(sample)
                    output.write(json.dumps(sample) + "\n")
                    output.flush()
                    continue
                sample["generation_complete_ms"] = now()
                if kind == "grounded":
                    sample["source_count"] = len(refs)
                    reply = check_citations(reply, refs)
                    sample["verification_complete_ms"] = now()
                sample["answer"] = reply
                timings = teacher.provider.latency
                sample["provider"] = timings
                sample["queue_admission_ms"] = round(dispatch + timings["queue_s"] * 1000, 2)
                sample["first_token_ms"] = round(dispatch + timings["first_token_s"] * 1000, 2)
                sample["model_start_ms"] = round(dispatch + timings["request_s"] * 1000, 2)
            if not reply:
                raise ValueError(f"Missing {kind} reply")
            sample["reply_complete_ms"] = now()
            visible(reply)
            sentence(reply)
            await audio
            sample["after"] = await snapshot(client)
            rows.append(sample)
            output.write(json.dumps(sample) + "\n")
            output.flush()

    def stats(values):
        values = sorted(values)
        return dict(
            n=len(values),
            median=statistics.median(values),
            minimum=min(values),
            p95=values[math.ceil(0.95 * len(values)) - 1],
            maximum=values[-1],
        )

    summary = {}
    for kind in sorted({r["kind"] for r in rows}):
        subset = [r for r in rows if r["kind"] == kind]
        summary[kind] = {
            key: stats([r[key] for r in subset if key in r])
            for key in sorted({key for r in subset for key in r if key.endswith("_ms")})
        }
        summary[kind]["errors"] = sum("error" in r for r in subset)
    path.with_suffix(".summary.json").write_text(json.dumps(summary, indent=2), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    parser.add_argument("--model", default="qwen3:1.7b")
    args = parser.parse_args()
    asyncio.run(run(args.destination, args.model))
