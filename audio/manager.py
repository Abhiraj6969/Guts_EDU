"""Own microphone turn routing, interruption, and live-audio backpressure."""
import asyncio
import hashlib
import time
from collections import deque

from PySide6.QtCore import QTimer


class AudioManager:
    def __init__(self, bridge, ai, mic, player, handle_phrase, mic_enabled, parent):
        self.bridge, self.ai = bridge, ai
        self.mic, self.player = mic, player
        self.handle_phrase, self.mic_enabled = handle_phrase, mic_enabled
        self.generation = 0
        self.last_fingerprint = None
        self.last_final_at = 0.0
        self.duplicate_finals = 0
        self.manual = False
        self.closed = False
        self.pending = None
        self.task = None
        self.live_question = None
        self.watchdog = QTimer(parent)
        self.watchdog.setSingleShot(True)
        self.watchdog.timeout.connect(self._retry)
        self.chunks = deque(maxlen=20)
        self.sender = None

    def pcm(self, pcm):
        if self.closed or self.manual or not self.mic_enabled() or not self.ai.is_live_connected:
            return
        self.chunks.append(pcm)
        if self.sender is None:
            self.sender = self.bridge.spawn(self._send())

    async def _send(self):
        try:
            while self.chunks and self.ai.is_live_connected:
                await self.ai.send_audio_pcm(self.chunks.popleft())
        finally:
            if self.sender is asyncio.current_task():
                self.chunks.clear()
                self.sender = None

    def phrase(self, audio, manual=False):
        if self.closed or not self.mic_enabled():
            return
        fingerprint = hashlib.blake2s(audio,digest_size=12).digest()
        now = time.monotonic()
        if fingerprint == self.last_fingerprint and now-self.last_final_at < 1:
            self.duplicate_finals += 1
            return
        self.last_fingerprint, self.last_final_at = fingerprint, now
        if self.ai.is_live_connected and not manual:
            self.live_question = audio
            self.watchdog.start(3500)
        elif self.task:
            self.pending = audio
        else:
            self.task = self.bridge.spawn(self._process(audio))
        return True

    async def _process(self, audio):
        try:
            await self.handle_phrase(audio)
        finally:
            if self.task is asyncio.current_task():
                self.task = None
                pending, self.pending = self.pending, None
                if pending and not self.closed and self.mic_enabled():
                    self.task = self.bridge.spawn(self._process(pending))

    def _retry(self):
        question, self.live_question = self.live_question, None
        if question and not self.closed and self.mic_enabled():
            self.bridge.spawn(self._switch(question, self.generation))

    async def _switch(self, question, generation):
        await self.ai.stop_live()
        if generation == self.generation:
            self.last_fingerprint = None
            self.phrase(question, manual=True)

    def receive(self, pcm):
        self.watchdog.stop()
        self.live_question = None
        if self.closed or self.manual:
            return False
        self.player.enqueue(pcm)
        return True

    def clear(self):
        self.generation += 1
        self.last_fingerprint = None
        self.watchdog.stop()
        self.manual = False
        self.pending = self.live_question = None
        self.chunks.clear()
        if self.sender:
            self.sender.cancel()
            self.sender = None
        if self.task:
            self.task.cancel()
            self.task = None

    def begin_manual(self):
        self.clear()
        self.manual = True
        self.mic.begin_manual_phrase()

    def finish_manual(self):
        audio = self.mic.finish_manual_phrase()
        self.manual = False
        if audio:
            self.phrase(audio, manual=True)
        return bool(audio)

    def close(self):
        self.closed = True
        self.clear()
        self.mic.stop()
        self.player.stop()
