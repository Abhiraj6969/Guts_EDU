import asyncio
from unittest.mock import AsyncMock

import pytest

from app.resilience.remote import RemoteFailure, Unavailable
from app.resilience.session_route import Route, SessionRoute


@pytest.mark.asyncio
async def test_route_retains_context_and_last_healthy_provider():
    primary = AsyncMock(side_effect=[RemoteFailure(503), "recovered"])
    alternate = AsyncMock(side_effect=["first", "second", ConnectionError()])
    session = SessionRoute(Route("primary", primary), Route("alternate", alternate))
    turns = [{"role": "user", "content": "first"}]
    assert await session.answer(turns) == ("alternate", "first")
    turns.append({"role": "user", "content": "follow-up"})
    assert await session.answer(turns) == ("alternate", "second")
    assert primary.await_count == 1 and alternate.await_args.args[0] == turns
    assert await session.answer(turns) == ("primary", "recovered")


@pytest.mark.asyncio
async def test_route_preserves_cancellation_permission_errors_and_attempt_bound():
    alternate = AsyncMock(side_effect=ConnectionError())
    primary = AsyncMock(side_effect=[RemoteFailure(403), asyncio.CancelledError(), ConnectionError()])
    session = SessionRoute(Route("primary", primary), Route("alternate", alternate))
    with pytest.raises(RemoteFailure):
        await session.answer([])
    with pytest.raises(asyncio.CancelledError):
        await session.answer([])
    alternate.assert_not_called()
    with pytest.raises(Unavailable):
        await session.answer([])
    alternate.assert_awaited_once()
