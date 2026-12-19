"""Streaming, loopback-only model inference."""

import asyncio
from app.core.trace import mark, notebook_progress
from app.cognition.live_notes import NotebookStream, live_notes, notify
import json
import os
import time
from contextlib import aclosing
from collections.abc import AsyncIterator
from typing import Protocol

import aiohttp
import httpx
import psutil

from app.core.resources import bounded_messages, integer_setting

MODELS = {"qwen3:1.7b": 1400, "qwen3:4b": 2600, "qwen3.5:4b": 3300, "gemma3:4b": 3400}
LOCAL_ALTERNATES = {"qwen3:1.7b": "qwen3:4b", "qwen3:4b": "qwen3:1.7b"}
from app.providers.runtime import BASE
from app.providers.manager import ModelManager


class BackgroundInterrupted(Exception):
    """A foreground request is waiting for the inference slot."""


class RequestTimeout(RuntimeError):
    """Deadline expired. Never replay a possibly dispatched generation."""


class ModelProvider(Protocol):
    def stream(self, messages: list[dict]) -> AsyncIterator[str]: ...


class Ollama:
    def __init__(self, model="qwen3:1.7b"):
        if model not in MODELS:
            raise ValueError(f"Unsupported local model {model}")
        self.model = model
        self.selected_model = model
        self.allow_local_fallback = integer_setting("GUTS_LOCAL_FALLBACK", 1, 0, 1)
        self.last_recovery = None
        self.manager = ModelManager(model, integer_setting("GUTS_RESIDENT_GRACE_SECONDS", 0, 0, 60))
        self.errors = self.manager.health
        self.retry_after = self.manager.cooldowns
        self.slot = self.manager.slot
        self.context = integer_setting("GUTS_CONTEXT", 4096, 2048, 8192)
        self.max_output = integer_setting("GUTS_OUTPUT", 384, 32, 1024)
        self.latency = {}
        self.runtime = self.manager.runtime
        self.queue_timeout = integer_setting("GUTS_QUEUE_SECONDS", 20, 1, 300)
        self.connect_timeout = integer_setting("GUTS_CONNECT_SECONDS", 5, 1, 60)
        self.first_timeout = integer_setting("GUTS_FIRST_SECONDS", 45, 1, 300)
        self.idle_timeout = integer_setting("GUTS_IDLE_SECONDS", 30, 1, 300)
        self.total_timeout = integer_setting("GUTS_TURN_SECONDS", 120, 1, 600)
        self.notes_timeout = integer_setting("GUTS_NOTES_SECONDS", 300, 1, 900)

    @property
    def lease(self):
        return self.manager.lease

    def cooldown(self, model):
        return max(0, self.retry_after.get(model, 0) - time.monotonic())

    async def _open_chat(self, transport, payload):
        url = BASE + "/api/chat"
        try:
            response = await transport.post(url, json=payload, allow_redirects=False)
        except aiohttp.ClientConnectorError:
            # Connection setup failed before the request could reach the model.
            async with httpx.AsyncClient(base_url=BASE, trust_env=False, timeout=5) as client:
                await self.runtime.ensure(client)
            response = await transport.post(url, json=payload, allow_redirects=False)
        alternate = LOCAL_ALTERNATES.get(payload["model"])
        if response.status != 404 or not alternate or not self.allow_local_fallback:
            return response
        # No content has been delivered. Confirm a missing installed model before switching.
        response.close()
        async with transport.get(BASE + "/api/tags", allow_redirects=False) as tags:
            tags.raise_for_status()
            catalog = await tags.json()
            entries = catalog.get("models") if isinstance(catalog, dict) else None
            if not isinstance(entries, list):
                raise ValueError("Invalid local model inventory")
            installed = {row.get("name") for row in entries if isinstance(row, dict)
                         and isinstance(row.get("name"), str)}
        reserve = (MODELS[alternate] + 1280) * 1024**2
        if payload["model"] in installed or alternate not in installed or self.cooldown(alternate) or psutil.virtual_memory().available < reserve:
            raise RuntimeError(f"Local model unavailable. No eligible local replacement for {payload['model']}.")
        self.errors[payload["model"]] = "missing_model"
        self.retry_after[payload["model"]] = time.monotonic() + 60
        payload["model"] = alternate
        payload["keep_alive"] = 0
        return await transport.post(url, json=payload, allow_redirects=False)

    async def stream(self, messages, schema=None):
        # Keep timeouts inside anext so a slow UI callback cannot cancel its owner.
        loop = asyncio.get_running_loop()
        started = loop.time()
        deadline = started + (self.notes_timeout if schema else self.total_timeout)
        turn = {"stage": "queue", "model": self.selected_model}
        async with aclosing(self._tokens(messages, schema, turn)) as source:
            while True:
                try:
                    if loop.time() >= deadline:
                        raise TimeoutError
                    async with asyncio.timeout_at(deadline):
                        token = await anext(source)
                    if loop.time() >= deadline:
                        raise TimeoutError
                except StopAsyncIteration:
                    return
                except TimeoutError as exc:
                    stage = "overall request" if loop.time() >= deadline else turn["stage"]
                    self.latency = {"reason": "timeout", "stage": stage, "model": turn["model"],
                                    "total_s": loop.time() - started}
                    if turn["stage"] != "queue":
                        self.errors[turn["model"]] = stage + " timeout"
                    raise RequestTimeout(f"Local model unavailable. Timed out during {stage}. Please try again.") from exc
                yield token

    async def _tokens(self, messages, schema, turn):
        started = time.monotonic()
        first = None
        output = min(1536, self.context // 2) if schema else self.max_output
        context=self.context
        rich = schema and "minItems" in schema.get("properties",{}).get("notes",{})
        if rich:
            if "GUTS_CONTEXT" not in os.environ and self.model=="qwen3:1.7b":
                context=max(6144,context)
            output = min(5200, max(output,context-2650))
        payload = {
            "model": self.model,
            "messages": bounded_messages(messages, context, output),
            "stream": True,
            "options": {"num_ctx": context, "num_predict": output},
        }
        if rich:
            payload["options"].update(temperature=0.45,repeat_penalty=1.12)
        cpu_only = os.getenv("GUTS_CPU_ONLY", "0" if self.model == "qwen3:1.7b" else "1") == "1"
        if cpu_only:
            payload["options"]["num_gpu"] = 0
        if self.model.startswith("qwen"):
            payload["think"] = False
        if schema:
            payload["format"] = schema
        try:
            mark("queue", waiting=len(self.slot.waiters))
            if schema:
                notify("Waiting for the local model")
            async with self.manager.admit("notes" if schema else "chat", self.queue_timeout):
                selected = self.selected_model
                turn["model"] = selected
                payload["model"] = selected
                admitted = time.monotonic()
                mark("admitted", model=selected)
                if schema:
                    notify("Preparing "+selected)
                with self.lease.request(schema is None, cpu_only) as seconds:
                    payload["keep_alive"] = f"{seconds}s" if seconds else 0
                    mark("lease", seconds=seconds, grace=self.lease.grace_seconds, cpu_only=cpu_only,
                         available_mib=self.lease.available_mib)
                    turn["stage"] = "first response"
                    loop = asyncio.get_running_loop()
                    first_deadline = loop.time() + (self.notes_timeout if schema else self.first_timeout)
                    timeout = aiohttp.ClientTimeout(total=None, sock_connect=self.connect_timeout, sock_read=None)
                    async with aiohttp.ClientSession(trust_env=False, timeout=timeout) as transport:
                        request_started = time.monotonic()
                        async with asyncio.timeout_at(first_deadline):
                            response = await self._open_chat(transport, payload)
                        turn["model"] = payload["model"]
                        async with response:
                            response.raise_for_status()
                            completed = False
                            while True:
                                read_by = first_deadline if first is None else last_content + self.idle_timeout
                                async with asyncio.timeout_at(read_by):
                                    line = await response.content.readline()
                                if loop.time() >= read_by:
                                    raise TimeoutError
                                if not line:
                                    break
                                event = json.loads(line)
                                if event.get("error"):
                                    raise RuntimeError("Ollama could not generate this answer.")
                                if schema and not event.get("done") and self.slot.foreground_waiting:
                                    raise BackgroundInterrupted
                                if token := event.get("message", {}).get("content"):
                                    if not isinstance(token, str):
                                        raise ValueError("Invalid local response content")
                                    if first is None:
                                        mark("token")
                                        first = time.monotonic() - started
                                        turn["stage"] = "stream inactivity"
                                    yield token
                                    last_content = loop.time()
                                if event.get("done"):
                                    self.latency = {
                                        "reason": event.get("done_reason"), "budget": output,
                                        "model": payload["model"],
                                        "queue_s": admitted - started,
                                        "request_s": request_started - started,
                                        "first_token_s": first,
                                        "total_s": time.monotonic() - started,
                                        "input_tokens": event.get("prompt_eval_count"),
                                        "output_tokens": event.get("eval_count"),
                                        "load_s": event.get("load_duration", 0) / 1e9 if "load_duration" in event else None,
                                        "prompt_eval_s": event.get("prompt_eval_duration", 0) / 1e9 if "prompt_eval_duration" in event else None,
                                        "generation_s": event.get("eval_duration", 0) / 1e9 if "eval_duration" in event else None,
                                    }
                                    completed = True
                                    if event.get("done_reason") == "length":
                                        if schema:
                                            raise RuntimeError("The structured response reached its length limit. Try a smaller section.")
                                        yield "\n\n[Incomplete response: generation reached its length limit.]"
                            if not completed:
                                raise RuntimeError("Local generation was interrupted.")
                            if first is not None:
                                self.errors.pop(payload["model"], None)
                                self.retry_after.pop(payload["model"], None)
                            if payload["model"] != selected and first is not None and not schema:
                                self.last_recovery = {"from": selected, "to": payload["model"], "reason": "missing model"}
                                self.selected_model = payload["model"]
                                self.manager.switch(self.selected_model)
        except TimeoutError:
            raise
        except (httpx.HTTPError, aiohttp.ClientError, ValueError) as exc:
            self.errors[payload["model"]] = type(exc).__name__
            if payload["model"] != self.selected_model:
                self.retry_after[payload["model"]] = time.monotonic() + 60
            raise RuntimeError(
                f"Local model unavailable. Check Ollama and the installed {self.model} model."
            ) from exc

    async def answer(self, messages, schema=None):
        if not schema:
            return await self._answer(messages, schema)
        try:
            async with asyncio.timeout(self.notes_timeout):
                return await self._answer(messages, schema)
        except TimeoutError as exc:
            raise RequestTimeout("Local model unavailable. Notes preparation timed out.") from exc

    async def _answer(self, messages, schema):
        for attempt in range(3):
            try:
                progress = notebook_progress.get() if schema else None
                parser = NotebookStream() if schema and live_notes.get() else None
                last = 0
                parts = []
                async for token in self.stream(messages, schema):
                    parts.append(token)
                    if parser:
                        parser.feed(token)
                        now = time.monotonic()
                        if now-last >= .08:
                            notify("Draft", parser.markdown())
                            last = now
                    if progress and "]" in token:
                        prefix = "".join(parts)
                        offset = prefix.find('"roadmap"')
                        if offset >= 0:
                            try:
                                outline, _ = json.JSONDecoder().raw_decode(prefix, prefix.index("[", offset))
                            except ValueError:
                                continue
                            if (isinstance(outline, list) and 1 <= len(outline) <= 10
                                    and all(isinstance(s, str) and 0 < len(s.strip()) <= 150 for s in outline)):
                                progress("Draft roadmap", outline)
                                mark("outline")
                                progress = None
                if parser:
                    notify("Draft", parser.markdown())
                reply = "".join(parts).strip()
                break
            except BackgroundInterrupted:
                if attempt == 2:
                    raise RuntimeError("Notes paused for live questions. Please retry shortly.")
        if not reply:
            raise RuntimeError("Local model returned an empty response.")
        return reply
