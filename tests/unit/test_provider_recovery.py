import asyncio
from unittest.mock import AsyncMock

import pytest

from app.resilience.remote import Gate, Limits, RemoteFailure, Unavailable


@pytest.mark.asyncio
async def test_late_success_cannot_close_an_open_circuit():
    gate = Gate(Limits(30, 100, 50, 2), lambda: 1, threshold=1)
    entered = asyncio.Event()
    finish = asyncio.Event()

    async def slow():
        entered.set()
        await finish.wait()
        return "ok"

    pending = asyncio.create_task(gate.run(slow, tokens=4))
    await entered.wait()
    with pytest.raises(RemoteFailure):
        await gate.run(AsyncMock(side_effect=RemoteFailure(503)), tokens=4)
    finish.set()
    assert await pending == "ok"
    assert gate.state == "OPEN"


@pytest.mark.asyncio
async def test_retry_after_and_background_reservation():
    gate = Gate(Limits(10, 100, 10, 2), lambda: 1)
    remote = AsyncMock(side_effect=[RemoteFailure(429, retry_after="0.05"), "ok"])
    assert await gate.run(remote, tokens=5) == "ok"
    assert remote.await_count == 2
    with pytest.raises(Unavailable):
        await gate.run(AsyncMock(), tokens=75, interactive=False)
    assert await gate.run(AsyncMock(return_value="ok"), tokens=75) == "ok"
