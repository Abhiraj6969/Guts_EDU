"""Version 1, developer-visible route evaluation, no model calls."""
import json
import sys
import time
from pathlib import Path

from app.cognition.router import DynamicCognitiveRouter
from app.verification.math import calculate


CASES = {
    "fast": ("Good morning, Jarvis!", "81/9", "Simplify x+x", "7^2 + 8", "Namaste!", "What is inertia?"),
    "smart": ("Where did we leave off?", "Rewrite this for a beginner.", "Tell me a story about clouds.",
              "Why are leaves green?", "Help me understand a ratio.", "I'm feeling nervous.",
              "Translate that into Hindi.", "Give an example of an IP address."),
    "deep": ("Contrast gravity and magnetism.", "Explain the differences between solids and gases.",
             "Evaluate `2+9` and explain the result.", "Build a lesson on recursion with a quiz.",
             "Summarize both documents and identify disagreements.", "Derive the formula step by step."),
}


def run(output):
    router = DynamicCognitiveRouter()
    hits = 0
    with output.open("x", encoding="utf8") as log:
        for expected, requests in CASES.items():
            for question in requests:
                start = time.perf_counter()
                route = router.route(question)
                answer = route.reply or (calculate(question) if route.math else None)
                actual = route.path(answer) if hasattr(route, "path") else (
                    "fast" if answer is not None else "deep" if route.planning else "smart")
                elapsed = (time.perf_counter()-start)*1000
                hits += actual == expected
                log.write(json.dumps(dict(question=question, expected=expected, actual=actual,
                                          elapsed_ms=elapsed, capabilities=vars(route)))+"\n")
    print(hits, "/", sum(map(len, CASES.values())))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
