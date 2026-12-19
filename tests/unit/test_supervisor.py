import asyncio
from graphlib import CycleError

import pytest

from app.cognition.supervisor import Supervisor, Task, Worker


def valid(value):
    return isinstance(value, int)


@pytest.mark.asyncio
async def test_fork_join_and_partial_results():
    entered = asyncio.Event()
    active = 0

    async def work(value, inputs):
        nonlocal active
        active += 1
        if active == 2:
            entered.set()
        await entered.wait()
        active -= 1
        return value + sum(inputs.values()) if value else None

    supervisor = Supervisor({"sum": Worker(work, valid, valid, 1)})
    plan = {"a": Task("sum", 2), "b": Task("sum", 3),
            "join": Task("sum", 1, ("a", "b")), "optional": Task("sum", 0, required=False)}
    board = await supervisor.execute(plan)
    assert board.complete and board.results == {"a": 2, "b": 3, "join": 6}
    assert board.status["optional"] == "failed"
    plan["dependent"] = Task("sum", 5, ("optional",))
    failed = await supervisor.execute(plan)
    assert not failed.complete and failed.status["dependent"] == "blocked"
    assert failed.results["join"] == 6 and "dependent" not in board.status
    with pytest.raises(CycleError):
        await supervisor.execute({"loop": Task("sum", 1, ("loop",))})
    with pytest.raises(ValueError):
        await supervisor.execute({"a": Task("sum", 2, ("unknown",))})


@pytest.mark.asyncio
async def test_worker_timeout_parent_cancel_and_exclusive_resource():
    started = asyncio.Event()
    running = 0

    async def wait(value, inputs):
        nonlocal running
        running += 1
        assert running == 1
        started.set()
        try:
            await asyncio.Event().wait()
        finally:
            running -= 1

    supervisor = Supervisor({"model": Worker(wait, valid, valid, 0.05, "ollama")})
    plan = {"one": Task("model", 1), "two": Task("model", 2)}
    board = await supervisor.execute(plan)
    assert list(board.status.values()) == ["timed_out", "timed_out"]
    started.clear()
    parent = asyncio.create_task(supervisor.execute(plan))
    await started.wait()
    parent.cancel()
    with pytest.raises(asyncio.CancelledError):
        await parent
    assert running == 0
