"""Replay the reviewed neural-network prompts with a fresh local student profile."""

import asyncio
import json
import sys
import tempfile
import time
import re
import httpx
from app.core.trace import trace
from app.providers.runtime import BASE
from benchmarks.residency import inventory, prepare
from pathlib import Path

from app.providers.desktop import LocalTeacher
from core.ai_manager import AIManager
from core.config import AppConfig
from education.adaptive_learning import AdaptiveLearningEngine
from storage.database import Database
from storage.learning_profile import LearningProfileStore
from storage.memory import CompactMemoryBrain
from storage.passage_search import PassageSearch


REPLAY = (
    "Explain neural networks.", "Explain the role of weights.", "Why?",
    "Explain this more simply.", "Give me another example.", "Explain the previous example.",
    "What does the second number represent?", "Explain that in Hindi.",
    "Explain the same thing in Hinglish.", "Where is this written in my document?",
    "Show the relevant page.", "Explain the calculation again.", "What did I ask earlier?",
    "What was my previous mistake?", "Explain bias.", "Compare bias with weight.",
    "Change the subject to computer networking.", "Explain an IP address.",
    "What is the difference between IPv4 and IPv6?", "Return to the previous neural-network lesson.",
    "Could you rephrase that in English?", "Which page backs this up?",
)


LANGUAGE_TURNS = (
    "Explain the weights.", "Give me another example.",
    "Doosra number kya batata hai?", "इसे हिंदी में समझाओ।",
    "Ab Hinglish mein samjhao.", "Please explain that in English.",
    "Weight aur bias mein farak kya hai?",
)


async def run(output, turns=0, *, languages=False, condition=None):
    async with httpx.AsyncClient(base_url=BASE, trust_env=False, timeout=60) as client:
        await replay(output, turns, languages, condition, client)


async def replay(output, turns, languages, condition, client):
    with tempfile.TemporaryDirectory() as folder, output.open("x", encoding="utf8") as log:
        cfg = AppConfig(data_dir=Path(folder))
        store = LearningProfileStore(Database(cfg.db_path))
        teacher = LocalTeacher(cfg.local_model)
        manager = AIManager(cfg, teacher, PassageSearch(store.db), AdaptiveLearningEngine(store),
                            CompactMemoryBrain(store.db))
        manager.lesson_topic = "neural-networks"
        profile = store.get_profile()
        profile.language = "English"
        if turns:
            manager.lesson_material_id = store.add_material("Primer", "", "txt",
                "--- Page 2 ---\nWeights scale inputs in neural networks. Input 3 times weight 2 gives 6."
                "\n--- Page 7 ---\nBias is an additive offset.", [], [])
        previous = ""
        for question in LANGUAGE_TURNS if languages else REPLAY[:turns] if turns else (
            "Does a bias automatically fix missing features? Answer in two sentences.",
            "Give another example.",
            "For a cat or dog image classifier, is a pixel value the target label? Answer in two sentences.",
            "Does every weight update guarantee a better next prediction? Answer in two sentences.",
            "Give a training and testing example for classifying circles and squares in two sentences.",
        ):
            teacher.provider.latency = {}
            before = None
            if condition and question in [REPLAY[i] for i in (0,1,2,3,17,18)]:
                before = (await prepare(client, teacher, condition == "warm")
                          if condition in ("cold", "warm") else await inventory(client))
            events, segments = {}, []
            start = time.perf_counter()
            token = trace.set((start, events))
            partials = []
            teacher.on_partial = lambda text: partials.append(time.perf_counter()-start) if text.strip() and not partials else None
            teacher.on_sentence = lambda text: segments.append([time.perf_counter()-start, text])
            try:
                sources, answer = await asyncio.wait_for(manager.text(profile, question, ""), 45)
            except Exception as exc:
                sources, answer = "", f"ERROR {type(exc).__name__} {exc}"
            finally:
                elapsed = time.perf_counter()-start
                trace.reset(token)
            after = await inventory(client) if before is not None else None
            complete = [s for s in segments if re.search(r"[.!?।]$", s[1])]
            log.write(json.dumps(dict(question=question, answer=answer, previous=previous, sources=sources,
                                      condition=condition, before=before, after=after, stages=events,
                                      segments=segments, first_sentence_s=complete[0][0] if complete else None,
                                      paint_s=None,
                                      state=vars(manager.dialogue) if hasattr(manager, "dialogue") else None,
                                      first_partial_s=next(iter(partials), None), elapsed_s=elapsed,
                                      provider=teacher.provider.latency)) + "\n")
            log.flush()
            previous = answer


if __name__ == "__main__":
    option = sys.argv[2] if len(sys.argv)>2 else "0"
    asyncio.run(run(Path(sys.argv[1]), 0 if option == "languages" else int(option), languages=option == "languages",
                    condition=sys.argv[3] if len(sys.argv)>3 else None))
