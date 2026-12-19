"""Per-request dependency execution for validated local worker outputs."""

import asyncio
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from graphlib import TopologicalSorter
from types import MappingProxyType


@dataclass(frozen=True)
class Worker:
    run: Callable[[object, Mapping], Awaitable]
    accepts: Callable[[object], bool]
    validates: Callable[[object], bool]
    timeout: float
    resource: str = "cpu"


@dataclass(frozen=True)
class Task:
    capability: str
    argument: object = None
    needs: tuple[str, ...] = ()
    required: bool = True


@dataclass
class Blackboard:
    status: dict[str, str] = field(default_factory=dict)
    results: dict = field(default_factory=dict)
    errors: dict[str, str] = field(default_factory=dict)
    complete: bool = False


class Supervisor:
    def __init__(self, registry, concurrency=2):
        if not 1 <= concurrency <= 8:
            raise ValueError("Invalid worker capacity")
        self.registry = dict(registry)
        self.concurrency = concurrency

    async def execute(self, plan):
        if not 1 <= len(plan) <= 32:
            raise ValueError("Invalid task count")
        for task in plan.values():
            if task.capability not in self.registry or set(task.needs).difference(plan):
                raise ValueError("Unknown worker or dependency")
            if not self.registry[task.capability].accepts(task.argument):
                raise ValueError("Invalid worker input")
        graph = TopologicalSorter({name: task.needs for name, task in plan.items()})
        graph.prepare()
        board = Blackboard(status=dict.fromkeys(plan, "queued"))
        active = {}
        ready = []
        busy = set()

        async def run(name, task, worker):
            inputs = MappingProxyType({key: board.results[key] for key in task.needs})
            board.status[name] = "running"
            try:
                async with asyncio.timeout(worker.timeout):
                    value = await worker.run(task.argument, inputs)
                    if not worker.validates(value):
                        raise ValueError("Invalid worker output")
                board.results[name] = value
                board.status[name] = "completed"
            except asyncio.CancelledError:
                board.status[name] = "cancelled"
                raise
            except Exception as exc:
                board.errors[name] = type(exc).__name__
                board.status[name] = "timed_out" if isinstance(exc, TimeoutError) else "failed"

        try:
            while graph.is_active():
                ready.extend(graph.get_ready())
                for name in ready.copy():
                    task = plan[name]
                    worker = self.registry[task.capability]
                    if any(key not in board.results for key in task.needs):
                        board.status[name] = "blocked"
                        graph.done(name)
                    elif len(active) >= self.concurrency or worker.resource in busy:
                        continue
                    else:
                        if worker.resource != "cpu":
                            busy.add(worker.resource)
                        active[asyncio.create_task(run(name, task, worker))] = name
                    ready.remove(name)
                if active:
                    done, _ = await asyncio.wait(active, return_when=asyncio.FIRST_COMPLETED)
                    for job in done:
                        name = active.pop(job)
                        busy.discard(self.registry[plan[name].capability].resource)
                        graph.done(name)
        finally:
            for job in active:
                job.cancel()
            await asyncio.gather(*active, return_exceptions=True)
        board.complete = all(name in board.results for name, task in plan.items() if task.required)
        return board
