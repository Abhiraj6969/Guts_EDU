"""Admission and recovery policy for a future eligible provider or a simulator.

Create one gate per provider/project. Counters are process-local; the caller supplies
verified limits and the provider-specific daily reset boundary.
"""

import asyncio
import random
import time
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime


class RemoteFailure(Exception):
    def __init__(self, status, retry_after=None, daily=False):
        self.status, self.retry_after, self.daily = status, retry_after, daily
        kinds = {
            400: "invalid_request",
            401: "authentication",
            403: "permission",
            404: "model_unavailable",
            429: "daily_quota" if daily else "rate_limit",
            500: "internal",
            503: "overload",
        }
        self.kind = kinds.get(status, "provider_error")
        super().__init__(self.kind)


class Unavailable(Exception):
    pass


@dataclass(frozen=True)
class Limits:
    rpm: int
    tpm: int
    daily: int
    concurrent: int
    reserve: float = 0.2

    def __post_init__(self):
        if min(self.rpm, self.tpm, self.daily, self.concurrent) < 1 or not 0 <= self.reserve < 1:
            raise ValueError("Invalid project limits")


def retry_delay(value):
    if value is None:
        return 0
    try:
        return max(0, float(value))
    except ValueError:
        try:
            return max(0, (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds())
        except (ValueError, TypeError, OverflowError):
            return 0


class Gate:
    def __init__(self, limits, day, *, threshold=3, cooldown=20, clock=time.monotonic):
        self.limits, self.day, self.clock = limits, day, clock
        if threshold < 1 or cooldown <= 0:
            raise ValueError("Invalid breaker threshold or cooldown")
        self.threshold, self.cooldown = threshold, cooldown
        self.generation = 0
        self.retry_at = 0
        self.history = deque()
        self.balance = limits.rpm
        self.updated = clock()
        self.today, self.used, self.active = day(), 0, 0
        self.state, self.failures, self.until = "CLOSED", 0, 0

    def admit(self, tokens, interactive):
        now, limits = self.clock(), self.limits
        if self.today != self.day():
            self.today, self.used = self.day(), 0
        if now < self.retry_at:
            raise Unavailable("Provider requested a delay")
        if self.state == "HALF_OPEN" or (self.state == "OPEN" and now < self.until):
            raise Unavailable("Circuit open")
        while self.history and now - self.history[0][0] >= 60:
            self.history.popleft()
        self.balance = min(limits.rpm, self.balance + (now - self.updated) * limits.rpm / 60)
        self.updated = now
        fraction = 1 if interactive else 1 - limits.reserve
        if (
            tokens < 1
            or self.balance < 1
            or len(self.history) + 1 > limits.rpm * fraction
            or sum(t for _, t in self.history) + tokens > limits.tpm * fraction
            or self.used + 1 > limits.daily * fraction
            or self.active >= limits.concurrent
        ):
            raise Unavailable("Admission budget exhausted")
        if self.state == "OPEN":
            self.state = "HALF_OPEN"
        self.active += 1
        self.used += 1
        self.balance -= 1
        self.history.append((now, tokens))

    async def run(self, operation, *, tokens, interactive=True, deadline=3, attempts=2):
        end = self.clock() + deadline
        for attempt in range(attempts):
            if self.clock() >= end:
                raise Unavailable("Interactive deadline reached")
            self.admit(tokens, interactive)
            generation = self.generation
            probe = self.state == "HALF_OPEN"
            try:
                result = await asyncio.wait_for(operation(), max(0, end - self.clock()))
                if self.generation == generation:
                    self.state, self.failures = "CLOSED", 0
                return result
            except (RemoteFailure, TimeoutError, ConnectionError) as error:
                status = getattr(error, "status", 503)
                if getattr(error, "daily", False):
                    self.used = self.limits.daily
                if self.generation != generation:
                    raise
                if status not in (429, 500, 503) or getattr(error, "daily", False):
                    if probe:
                        self.state = "CLOSED"
                    raise
                self.failures += 1
                wait = max(
                    retry_delay(getattr(error, "retry_after", None)), random.uniform(0.1, 0.3) * 2**attempt
                )
                if status == 429 or getattr(error, "retry_after", None) is not None:
                    self.retry_at = max(self.retry_at, self.clock() + wait)
                if self.failures >= self.threshold or probe:
                    self.generation += 1
                    self.state, self.until = "OPEN", self.clock() + max(wait, self.cooldown)
                    raise
                if attempt + 1 == attempts or self.clock() + wait >= end:
                    raise
            finally:
                self.active -= 1
                if probe and self.state == "HALF_OPEN" and self.generation == generation:
                    self.generation += 1
                    self.state, self.until = "OPEN", self.clock() + self.cooldown
            await asyncio.sleep(wait)
            # Windows event loops can wake a timer slightly before the monotonic
            # admission deadline. Recheck it before consuming the next attempt.
            while (remaining := self.retry_at - self.clock()) > 0:
                if self.retry_at >= end:
                    raise Unavailable("Interactive deadline reached")
                await asyncio.sleep(remaining)
        raise Unavailable("Retry budget exhausted")
