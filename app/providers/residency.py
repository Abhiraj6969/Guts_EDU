"""Track the local provider's lease requests without polling Ollama on the chat path."""

from contextlib import contextmanager
from time import monotonic

import psutil


class ModelLease:
    def __init__(self, model, grace_seconds=0):
        self.model = model
        self.grace_seconds = grace_seconds
        self.lease_until = 0.0
        self.last_success = None
        self.last_error = None
        self.busy = False

    @contextmanager
    def request(self, foreground, cpu_only):
        now = monotonic()
        available = psutil.virtual_memory().available
        self.available_mib = available // 2**20
        seconds = 600 if available >= 3 * 1024**3 else 0
        if (not seconds and foreground and cpu_only and self.model == "qwen3:1.7b"
                and now < self.lease_until and available >= 1280 * 1024**2):
            seconds = self.grace_seconds
        self.busy = True
        self.lease_until = 0.0
        try:
            yield seconds
        except Exception as error:
            self.last_error = type(error).__name__
            raise
        else:
            self.last_success = monotonic()
            self.lease_until = self.last_success + seconds
            self.last_error = None
        finally:
            self.busy = False
