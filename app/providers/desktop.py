"""Local teacher used by the Qt desktop session."""

from contextlib import aclosing
import re
import time
from collections import deque

from app.cognition.notebook import chapter
from app.providers.local import Ollama
from app.providers.nvidia import NvidiaCloudProvider
from app.verification.principles import guidance, needs_review, next_illustration, review_answer


class LocalTeacher:
    is_configured = False  # Legacy flag specifically for remote Live/vision features.
    is_live_connected = False

    def __init__(self, model, nvidia_api_key: str = "", nvidia_model: str = ""):
        ollama = Ollama(model)
        self.provider = NvidiaCloudProvider(ollama, api_key=nvidia_api_key, model=nvidia_model) if (nvidia_api_key or "").strip() else ollama
        self.on_sentence = None
        self.on_partial = None
        self.history = deque(maxlen=4)

    async def ask_text(self, prompt, question):
        hints = guidance(prompt[:250],question[:400])
        if len(self.history) >= 2 and re.fullmatch(
                r"(?:why|(?:why[?., ]+)?(?:can you |please )?(?:give|show|share|explain|use|try) "
                r"(?:me )?(?:(?:a|an|one|another|more|different|new|simpler|worked) ){0,4}"
                r"example(?: of (?:that|this)| using the same concept)?)",
                question.strip(" .?!"), re.I):
            hints = guidance(prompt[:250], self.history[-2]["content"] + " " + question[:400])
            if "example" in question.casefold():
                reply = next_illustration(hints, self.history[-1]["content"])
                if reply:
                    self.provider.latency = {"reason": "reviewed_example", "model": None}
                    return self._publish_review(question, reply)
        if hints:
            prompt = hints + "\n" + prompt
        messages = [
            {"role": "system", "content": prompt[:4500]},
            *self.history,
            {"role": "user", "content": question[:2500]},
        ]
        buffered = needs_review(hints)
        say = None if buffered else self.on_sentence
        partial = None if buffered else self.on_partial
        last_update=0.0
        parts = []
        pending = ""
        async with aclosing(self.provider.stream(messages)) as tokens:
            async for token in tokens:
                parts.append(token)
                if partial and time.monotonic()-last_update>=0.08:
                    partial("".join(parts).split("[VISUAL]")[0].split("[NOTE]")[0])
                    last_update=time.monotonic()
                pending += token
                if "[VISUAL]" in pending or "[NOTE]" in pending:
                    pending = re.split(r"\[(?:VISUAL|NOTE)\]", pending)[0]
                    if pending.strip() and say:
                        say(pending.strip())
                    say = None
                    pending = ""
                if say:
                    while match := re.search(r"[.!?\u0964](?:\s+|$)", pending):
                        sentence, pending = pending[: match.end()], pending[match.end() :]
                        say(sentence.strip())
        reply = "".join(parts).strip()
        if not reply:
            raise RuntimeError("Local model returned an empty response.")
        if buffered:
            reply = review_answer(hints, reply, self.history[-1]["content"] if self.history else "")
            return self._publish_review(question, reply)
        if pending.strip() and say:
            say(pending.strip())
        return self._remember(question, reply)

    def _publish_review(self, question, reply):
        visible = re.split(r"\[(?:VISUAL|NOTE)\]", reply)[0].strip()
        if self.on_partial:
            self.on_partial(visible)
        if self.on_sentence and visible:
            self.on_sentence(visible)
        return self._remember(question, reply)

    def _remember(self, question, reply):
        self.history.extend(
            [{"role": "user", "content": question[:400]}, {"role": "assistant", "content": reply[:600]}]
        )
        return reply

    async def chapter_notes(self, request, source, language):
        return await chapter(self.provider, request, source, language)

    async def stop_live(self):
        pass
