"""Optional request-scoped timing. Never retain user text in production."""
from contextvars import ContextVar
from time import perf_counter

notebook_progress = ContextVar("notebook_progress", default=None)
trace = ContextVar("turn_timings", default=None)


def mark(stage, **details):
    current = trace.get()
    if current is not None:
        start, events = current
        events[stage] = {"s": perf_counter() - start, **details}
