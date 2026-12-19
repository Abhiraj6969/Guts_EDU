"""Limit concurrent inference and prioritize interactive waiters."""

import asyncio
import heapq
import itertools
import os
from contextlib import asynccontextmanager


def integer_setting(name, default, minimum, maximum):
    value = int(os.environ.get(name, default))
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return value


class PrioritySlot:
    def __init__(self, capacity=16):
        self.capacity = capacity
        self.active = False
        self.waiters = []
        self.sequence = itertools.count()

    @property
    def foreground_waiting(self):
        return any(priority == 0 and not future.done() for priority, _, future in self.waiters)

    def release(self):
        while self.waiters:
            _, _, future = heapq.heappop(self.waiters)
            if not future.done():
                future.set_result(None)
                return
        self.active = False

    @asynccontextmanager
    async def use(self, priority, timeout=None):
        if self.active:
            if len(self.waiters) >= self.capacity:
                raise RuntimeError("The local tutor is busy. Try again shortly.")
            future = asyncio.get_running_loop().create_future()
            ticket = (priority, next(self.sequence), future)
            heapq.heappush(self.waiters, ticket)
            try:
                async with asyncio.timeout(timeout):
                    await future
            except (asyncio.CancelledError, TimeoutError):
                if ticket in self.waiters:
                    self.waiters.remove(ticket)
                    heapq.heapify(self.waiters)
                elif not future.cancelled():
                    self.release()
                raise
        else:
            self.active = True
        try:
            yield
        finally:
            self.release()


def bounded_messages(messages, context, output):
    # A UTF-8 byte upper bound also accommodates Hindi and symbols with mixed tokenization.
    budget = context - output - 64 - 12 * len(messages)
    if budget <= 0 or not messages:
        raise ValueError("Context budget is too small")

    def fit(message, size):
        content = message["content"].encode()[: max(0, size)].decode(errors="ignore")
        return {"role": message["role"], "content": content}

    final = fit(messages[-1], budget if len(messages) == 1 else 2 * budget // 3)
    remaining = budget - len(final["content"].encode())
    if len(messages) == 1:
        return [final]
    system = fit(messages[0], remaining if len(messages) == 2 else 2 * remaining // 3)
    remaining -= len(system["content"].encode())
    history = []
    for turn in reversed(messages[1:-1]):
        size = len(turn["content"].encode())
        if size > remaining:
            break
        history.append(turn)
        remaining -= size
    return [system, *reversed(history), final]
