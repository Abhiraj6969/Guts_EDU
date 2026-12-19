"""Configurable study session and break timer."""

from __future__ import annotations

from dataclasses import dataclass
import ctypes
import sys
import time


def study_seconds():
    """Elapsed awake time on Windows, monotonic time on other platforms."""
    if sys.platform == "win32":
        ticks = ctypes.c_ulonglong()
        if ctypes.windll.kernel32.QueryUnbiasedInterruptTime(ctypes.byref(ticks)):
            return ticks.value / 10_000_000
    return time.monotonic()


@dataclass
class TimerSnapshot:
    remaining_seconds: int
    elapsed_seconds: int
    paused: bool
    on_break: bool
    break_due: bool
    finished: bool

    def formatted_remaining(self) -> str:
        mins, secs = divmod(max(0, self.remaining_seconds), 60)
        return f"{mins:02d}:{secs:02d}"


class StudyTimer:
    """Tracks planned study time, elapsed time, and break intervals."""

    def __init__(self, planned_minutes: int = 60, break_interval_minutes: int = 40, *, clock=None) -> None:
        self.planned_seconds = max(60, planned_minutes * 60)
        self.remaining_seconds = self.planned_seconds
        self.elapsed_seconds = 0
        self.break_interval_seconds = max(300, break_interval_minutes * 60)
        self._since_last_break = 0
        self.paused = False
        self.on_break = False
        self.clock = clock
        self.started = self.last = clock() if clock else 0
        self.times = dict(active=0., paused=0., study_break=0., closing=0.)
        self.transitions = [(0., "active")]
        self.closing = False

    def sync(self):
        """Charge wall time to the state that owned it, including delayed Qt ticks."""
        if self.clock is None:
            return
        now = self.clock()
        delta = now - self.last
        self.last = now
        state = self.state()
        if state == "active":
            allowed = min(delta, max(0., self.planned_seconds-self.times["active"]))
            self.times["active"] += allowed
            self.times["closing"] += delta-allowed
        else:
            self.times[state] += delta

    def state(self):
        return "closing" if self.closing else "paused" if self.paused else "study_break" if self.on_break else "active"

    def transition(self):
        if self.clock and self.state() != self.transitions[-1][1]:
            self.transitions.append((round(self.last-self.started,3), self.state()))

    def close(self):
        self.tick(0)
        self.closing = True
        self.transition()

    def tick(self, seconds: int = 1) -> TimerSnapshot:
        if self.clock:
            self.sync()
            seconds = int(self.times["active"]) - self.elapsed_seconds
        break_due = False
        if not self.paused and not self.on_break and self.remaining_seconds > 0:
            step = min(seconds, self.remaining_seconds)
            self.remaining_seconds -= step
            self.elapsed_seconds += step
            self._since_last_break += step
            if self._since_last_break >= self.break_interval_seconds and self.remaining_seconds > 0:
                break_due = True
                self._since_last_break = 0

        return TimerSnapshot(
            remaining_seconds=self.remaining_seconds,
            elapsed_seconds=self.elapsed_seconds,
            paused=self.paused,
            on_break=self.on_break,
            break_due=break_due,
            finished=(self.remaining_seconds <= 0),
        )

    def set_paused(self, paused: bool) -> None:
        self.tick(0)
        self.paused = paused
        self.transition()

    def start_break(self) -> None:
        self.tick(0)
        self.on_break = True
        self.transition()

    def end_break(self) -> None:
        self.tick(0)
        self.on_break = False
        self.transition()
        self._since_last_break = 0
