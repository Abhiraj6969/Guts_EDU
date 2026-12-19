"""Recover a stopped local Ollama server using the installed executable."""

import asyncio
import os
import shutil
import subprocess
import time

import httpx

BASE = "http://127.0.0.1:11434"


class LocalRuntime:
    def __init__(self):
        self.last_start = float("-inf")
        self.lock = asyncio.Lock()
        self.child = None

    async def ensure(self, client):
        try:
            response = await client.get("/api/version", timeout=1)
            response.raise_for_status()
            return
        except (httpx.ConnectError, httpx.ConnectTimeout):
            pass
        if os.environ.get("GUTS_START_OLLAMA", "1") != "1":
            raise RuntimeError("Ollama is stopped. Start the local runtime to use the tutor.")
        async with self.lock:
            if time.monotonic() - self.last_start < 30:
                # Another request may have brought the service up while we waited.
                response = await client.get("/api/version", timeout=1)
                response.raise_for_status()
                return
            executable = shutil.which("ollama")
            if not executable:
                raise RuntimeError("Install Ollama to run the local text model.")
            self.last_start = time.monotonic()
            env = {
                **os.environ,
                "OLLAMA_HOST": "127.0.0.1:11434",
                "OLLAMA_NO_CLOUD": "1",
                "OLLAMA_MAX_LOADED_MODELS": "1",
            }
            self.child = subprocess.Popen(
                [executable, "serve"],
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            for _ in range(24):
                try:
                    response = await client.get("/api/version", timeout=0.5)
                    response.raise_for_status()
                    return
                except (httpx.ConnectError, httpx.ConnectTimeout):
                    await asyncio.sleep(0.25)
            raise RuntimeError("The local Ollama runtime could not start.")
