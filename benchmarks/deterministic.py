"""Check a 100-question deterministic exercise set with independently computed answers."""

import random
import statistics
import time

from app.verification.math import calculate


def cases():
    rng = random.Random(439)
    for _ in range(20):
        a, b = rng.sample(range(1, 60), 2)
        yield f"What is {a} + {b}?", str(a + b)
        yield f"calculate {a}*{b}", str(a * b)
        yield f"Solve x+{a}={a + b}", f"x = {b}"
        yield f"determinant [[{a},1],[1,{b}]]", str(a * b - 1)
        yield f"differentiate {a}*x+{b}", str(a)


if __name__ == "__main__":
    samples = list(cases())
    durations = []
    correct = 0
    for question, expected in samples:
        start = time.perf_counter()
        correct += calculate(question) == expected
        durations.append((time.perf_counter() - start) * 1000)
    start = time.perf_counter()
    for q, _ in samples:
        calculate(q)
    print(
        f"{correct}/{len(samples)} correct; median {statistics.median(durations):.3f} ms; "
        f"cached mean {(time.perf_counter() - start) * 1000 / len(samples):.4f} ms"
    )
