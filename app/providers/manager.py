"""Per-session resource policy. Never poll Ollama on the foreground path."""
import asyncio
from collections import Counter
from contextlib import asynccontextmanager, contextmanager
import os
from pathlib import Path
import subprocess
import threading
import time

import httpx
import psutil

from app.core.resources import PrioritySlot
from app.providers.residency import ModelLease
from app.providers.runtime import BASE, LocalRuntime


class ModelManager:
    def __init__(self, model, grace):
        self.slot = PrioritySlot()
        self.runtime = LocalRuntime()
        self.lease = ModelLease(model, grace)
        self.health = {}
        self.cooldowns = {}
        self.lock = threading.Lock()
        self.work = Counter()
        self.capabilities = {"chat": model, "notes": model, "embedding": "bge-m3",
                             "asr": os.getenv("GUTS_WHISPER_MODEL", "base"), "speech": "piper"}

    @contextmanager
    def track(self, kind):
        with self.lock:
            self.work[kind] += 1
        try:
            yield
        finally:
            with self.lock:
                self.work[kind] -= 1

    def optional_allowed(self):
        with self.lock:
            return not (self.slot.active or self.work["asr"] or self.work["speech"]
                        or psutil.virtual_memory().available < 2 * 1024**3)

    @asynccontextmanager
    async def admit(self, kind, timeout):
        priority = {"chat": 0, "query": 0, "notes": 2, "embedding": 3}[kind]
        async with self.slot.use(priority, timeout=timeout):
            with self.track(kind):
                yield

    async def snapshot(self):
        with self.lock:
            state = dict(active=dict(self.work), waiting=len(self.slot.waiters),
                         free_ram=psutil.virtual_memory().available, health=self.health.copy(),
                         capabilities=self.capabilities.copy(), cooldown_s={
                             k:max(0, v-time.monotonic()) for k,v in self.cooldowns.items()})
        state["gpu"] = await asyncio.to_thread(self.gpu_memory)
        try:
            async with httpx.AsyncClient(base_url=BASE, trust_env=False, timeout=2) as client:
                response = await client.get("/api/ps")
                response.raise_for_status()
                state["resident"] = [{k:m.get(k) for k in ("name","size","size_vram","expires_at")}
                                     for m in response.json()["models"]]
                tags = await client.get("/api/tags")
                tags.raise_for_status()
                state["installed"] = [m["name"] for m in tags.json()["models"]]
        except (httpx.HTTPError, KeyError, ValueError, TypeError):
            state.setdefault("resident", None)
            state.setdefault("installed", None)
        return state

    @staticmethod
    def gpu_memory():
        if os.name != "nt":
            return None
        exe = Path(os.environ["SystemRoot"]) / "System32" / "nvidia-smi.exe"
        try:
            out = subprocess.check_output(
                [str(exe), "--query-gpu=memory.free,memory.total,utilization.gpu", "--format=csv,noheader,nounits"],
                text=True, timeout=2, creationflags=subprocess.CREATE_NO_WINDOW)
            return [dict(zip(("free_mib","total_mib","utilization_pct"),
                             map(int,line.split(",")), strict=True)) for line in out.splitlines()]
        except (OSError, ValueError, subprocess.SubprocessError):
            return None

    def switch(self, model):
        self.capabilities.update(chat=model, notes=model)
        self.lease = ModelLease(model, self.lease.grace_seconds)
