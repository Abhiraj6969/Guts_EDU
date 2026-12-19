import asyncio
from unittest.mock import AsyncMock

import pytest

from app.education.skills import mastery
from app.resilience.remote import Gate, Limits, RemoteFailure, Unavailable
from app.verification.math import calculate


def test_breaker_daily_reset_and_retry():
    async def run():
        now = [0]
        day = [1]
        gate = Gate(Limits(20, 1000, 30, 1), lambda: day[0], clock=lambda: now[0], threshold=1, cooldown=10)
        op = AsyncMock(side_effect=RemoteFailure(503))
        with pytest.raises(RemoteFailure):
            await gate.run(op, tokens=5)
        with pytest.raises(Unavailable):
            await gate.run(op, tokens=5)
        now[0] = 15
        assert await gate.run(AsyncMock(return_value="ok"), tokens=5) == "ok"
        assert gate.state == "CLOSED"
        for status in (400, 401, 403, 404):
            op = AsyncMock(side_effect=RemoteFailure(status))
            with pytest.raises(RemoteFailure):
                await gate.run(op, tokens=10)
            assert op.await_count == 1
        with pytest.raises(RemoteFailure):
            await gate.run(AsyncMock(side_effect=RemoteFailure(429, daily=True)), tokens=2)
        with pytest.raises(Unavailable):
            await gate.run(op, tokens=2)
        day[0] += 1
        assert await gate.run(AsyncMock(return_value="ok"), tokens=1) == "ok"

    asyncio.run(run())


def test_quantities_and_input_limits():
    assert calculate("what is 0.1 + 0.2?") == "3/10"
    assert calculate("2^10000000") is None
    assert calculate("1/0") is None
    assert calculate("open('file')") is None
    with pytest.raises(ValueError):
        mastery(True, guess=float("nan"))
    assert mastery(True) > mastery(False)
