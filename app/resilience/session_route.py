"""Session-scoped routing among explicitly supplied answer providers."""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from app.resilience.remote import RemoteFailure, Unavailable


@dataclass(frozen=True)
class Route:
    name: str
    answer: Callable[[list[dict]], Awaitable[str]]


class SessionRoute:
    """Retain the last successful provider and allow one alternate per turn."""

    def __init__(self, primary: Route, alternate: Route):
        self.routes = (primary, alternate)
        self.preferred = 0

    async def answer(self, messages, *, deadline=10):
        async with asyncio.timeout(deadline):
            for index in (self.preferred, 1 - self.preferred):
                route = self.routes[index]
                try:
                    text = await route.answer([dict(m) for m in messages])
                except RemoteFailure as error:
                    if error.status not in (429, 500, 502, 503, 504):
                        raise
                except (Unavailable, ConnectionError, TimeoutError):
                    pass
                else:
                    self.preferred = index
                    return route.name, text
        raise Unavailable("Both configured routes are unavailable")
