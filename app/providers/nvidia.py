"""NVIDIA Cloud API providers for fast Smart Notes (Kimi K3.1 Pro) and Focus Decisions (Nemotron / PPLX)."""

from __future__ import annotations

import json
import os
import re
import time
from typing import AsyncIterator

import httpx


NVIDIA_CHAT_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
NVIDIA_SYSTEMONE_URL = "https://integrate.api.nvidia.com/v1/systemone"
NVIDIA_DECISIONS_URL = "https://integrate.api.nvidia.com/v1/decisions"


class NvidiaCloudProvider:
    """Fast cloud provider using NVIDIA NIM (moonshotai/kimi-k3.1-pro) with Ollama fallback."""

    def __init__(self, fallback_ollama, api_key: str = "", model: str = "moonshotai/kimi-k3.1-pro") -> None:
        self._fallback = fallback_ollama
        self.api_key = (api_key or os.getenv("NVIDIA_API_KEY", "")).strip()
        self.model = (model or os.getenv("NVIDIA_TEXT_MODEL", "moonshotai/kimi-k3.1-pro")).strip()
        # Delegate local resource attributes so orchestrator/retrieval keep working seamlessly
        self.manager = fallback_ollama.manager
        self.slot = fallback_ollama.slot
        self.runtime = fallback_ollama.runtime
        self.errors = fallback_ollama.errors
        self.retry_after = fallback_ollama.retry_after
        self.latency: dict = {}
        self.selected_model = self.model if self.api_key else fallback_ollama.selected_model

    async def stream(self, messages: list[dict], schema: dict | None = None) -> AsyncIterator[str]:
        if not self.api_key:
            async for token in self._fallback.stream(messages, schema):
                yield token
            return

        payload: dict = {
            "model": self.model,
            "messages": messages,
            "max_tokens": 4096 if schema else 1024,
            "stream": True,
        }
        if "kimi" in self.model.lower():
            payload["reasoning_effort"] = "low"
        if schema:
            schema_hint = (
                "\n\nCRITICAL: Reply with ONLY a valid JSON object matching this JSON schema (no markdown fences, no extra text):\n"
                + json.dumps(schema, ensure_ascii=False)
            )
            msgs = [dict(m) for m in messages]
            msgs[0]["content"] = str(msgs[0].get("content", "")) + schema_hint
            payload["messages"] = msgs

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "text/event-stream",
            "Content-Type": "application/json",
        }
        started = time.monotonic()
        emitted = False
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0)) as client:
                async with client.stream("POST", NVIDIA_CHAT_URL, headers=headers, json=payload) as resp:
                    resp.raise_for_status()
                    async for raw_line in resp.aiter_lines():
                        if not raw_line or not raw_line.startswith("data:"):
                            continue
                        data_str = raw_line[5:].strip()
                        if data_str == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data_str)
                            delta = chunk["choices"][0].get("delta", {})
                            text = delta.get("content") or ""
                            if text:
                                emitted = True
                                yield text
                        except (ValueError, KeyError, IndexError):
                            continue
            if not emitted:
                raise RuntimeError("Empty stream from NVIDIA API")
            self.latency = {"reason": "nvidia_cloud", "model": self.model, "total_s": round(time.monotonic() - started, 2)}
        except Exception:
            if emitted:
                return
            async for token in self._fallback.stream(messages, schema):
                yield token

    async def answer(self, messages: list[dict], schema: dict | None = None) -> str:
        if not self.api_key:
            return await self._fallback.answer(messages, schema)

        from app.cognition.live_notes import live_notes, notify, NotebookStream
        from app.core.trace import mark, notebook_progress

        progress = notebook_progress.get() if schema else None
        parser = NotebookStream() if schema and live_notes.get() else None
        last = 0.0
        parts: list[str] = []
        try:
            async for token in self.stream(messages, schema):
                parts.append(token)
                if parser:
                    parser.feed(token)
                    now = time.monotonic()
                    if now - last >= 0.08:
                        notify("Draft", parser.markdown())
                        last = now
                if progress and "]" in token:
                    prefix = "".join(parts)
                    offset = prefix.find('"roadmap"')
                    if offset >= 0:
                        try:
                            outline, _ = json.JSONDecoder().raw_decode(prefix, prefix.index("[", offset))
                            if isinstance(outline, list) and outline:
                                progress("Draft roadmap", outline)
                                mark("outline")
                                progress = None
                        except ValueError:
                            pass
            if parser:
                notify("Draft", parser.markdown())
            reply = "".join(parts).strip()
            # Strip accidental markdown code fences if the model wrapped JSON
            if schema and reply.startswith("```"):
                reply = re.sub(r"^```(?:json)?\s*|\s*```$", "", reply, flags=re.S).strip()
            if schema:
                json.loads(reply)  # validate JSON before returning
            return reply
        except Exception:
            return await self._fallback.answer(messages, schema)


def classify_distraction(window_title: str, subject: str = "", topic: str = "") -> bool | None:
    """Use NVIDIA Nemotron-3.5-Decision-8B (0.67s) to decide if an active window is a study distraction."""
    title = (window_title or "").strip()
    if not title:
        return None
    decision_key = os.getenv("NVIDIA_DECISION_KEY", "").strip()
    pplx_key = os.getenv("NVIDIA_PPLX_DECISION_KEY", "").strip()

    body = {
        "model": "nvidia/nemotron-3.5-decision-8b",
        "state": f"Student is studying {subject or 'a subject'} ({topic or 'general'}). Active window title: {title}",
        "questions": {
            "is_distraction": {
                "type": "noul",
                "instructions": "Is this active window a non-study distraction (social media, gaming, entertainment video, memes, chat) rather than study/reference?",
                "criteria": {
                    "true": "Entertainment, gaming, social media, or unrelated video/chat.",
                    "false": "Educational content, coding IDE, PDF, notes, or GUTS EDU.",
                },
            }
        },
    }

    endpoints = []
    if decision_key:
        endpoints.append((NVIDIA_SYSTEMONE_URL, decision_key, "nvidia/nemotron-3.5-decision-8b"))
    if pplx_key:
        endpoints.append((NVIDIA_DECISIONS_URL, pplx_key, "perplexity-ai/pplx-decider-v1.3"))

    for url, key, model_name in endpoints:
        try:
            req_body = dict(body, model=model_name)
            resp = httpx.post(
                url,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json=req_body,
                timeout=1.5,
            )
            if resp.status_code == 200:
                ans = resp.json().get("answers", {}).get("is_distraction", {})
                val = ans.get("value")
                if isinstance(val, bool):
                    return val
                if isinstance(val, str):
                    return val.strip().lower() == "true"
        except Exception:
            continue
    return None
