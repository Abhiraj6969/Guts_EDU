import asyncio
from types import SimpleNamespace

import pytest

from app.providers import residency


def test_lease_requires_recent_success_and_memory_headroom(monkeypatch):
    memory = SimpleNamespace(available=4 * 1024**3)
    monkeypatch.setattr(residency.psutil, "virtual_memory", lambda: memory)
    now = [10]
    monkeypatch.setattr(residency, "monotonic", lambda: now[0])
    lease = residency.ModelLease("qwen3:1.7b", 20)
    with lease.request(True, True) as seconds:
        assert lease.busy and seconds == 600
    memory.available = 1400 * 1024**2
    with lease.request(True, True) as seconds:
        assert seconds == 20
    now[0] += 21
    with lease.request(True, True) as seconds:
        assert seconds == 0
    for foreground, cpu_only, available in ((False, True, 1400), (True, False, 1400), (True, True, 1000)):
        lease.lease_until = now[0] + 8
        memory.available = available * 1024**2
        with lease.request(foreground, cpu_only) as seconds:
            assert seconds == 0


@pytest.mark.parametrize("failure", [RuntimeError, asyncio.CancelledError, GeneratorExit])
def test_failed_or_cancelled_turn_invalidates_lease(monkeypatch, failure):
    monkeypatch.setattr(residency.psutil, "virtual_memory", lambda: SimpleNamespace(available=4*1024**3))
    lease = residency.ModelLease("qwen3:1.7b", 20)
    with pytest.raises(failure):
        with lease.request(True, True):
            raise failure()
    assert not lease.busy and not lease.lease_until and lease.last_success is None
