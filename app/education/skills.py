import math
import random

import networkx as nx

GRAPH = nx.DiGraph([("addition", "multiplication"), ("multiplication", "linear equations")])
ORDER = list(nx.topological_sort(GRAPH))


def mastery(correct, prior=0.2, transition=0.15, guess=0.2, slip=0.1):
    for value in (prior, transition, guess, slip):
        if not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError("Probability must lie in [0, 1]")
    known = prior * (1 - slip if correct else slip)
    unknown = (1 - prior) * (guess if correct else 1 - guess)
    posterior = known / (known + unknown) if known + unknown else prior
    return posterior + (1 - posterior) * transition


def practice(skill, estimate):
    bound = 5 if estimate < 0.5 else 12 if estimate < 0.8 else 30
    a, b = random.randint(1, bound), random.randint(1, bound)
    if skill == "addition":
        return f"{a} + {b} = ?", str(a + b)
    if skill == "multiplication":
        return f"{a} × {b} = ?", str(a * b)
    if skill == "linear equations":
        return f"Solve x + {a} = {a + b}", str(b)
    raise ValueError("Unknown skill")
