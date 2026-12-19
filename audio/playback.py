"""Chunked audio playback with barge-in interruption support."""

from __future__ import annotations

import queue
import threading


try:
    import sounddevice as sd
    HAS_SD = True
except Exception:
    HAS_SD = False


class AudioPlayer:
    """Plays 24kHz PCM16 audio chunks from Gemini Live with instant interrupt."""

    def __init__(self, sample_rate: int = 24000) -> None:
        self.sample_rate = sample_rate
        self._queue: queue.Queue[bytes | None] = queue.Queue()
        self.last_error = ""
        self._muted = False
        self._running = False
        self._thread: threading.Thread | None = None

    def set_muted(self, muted: bool) -> None:
        self._muted = muted
        if muted:
            self.interrupt()

    def start(self) -> None:
        if not HAS_SD or self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    def enqueue(self, pcm_bytes: bytes) -> None:
        if not self._muted and self._running:
            self._queue.put(pcm_bytes)

    def interrupt(self) -> None:
        """Clear pending audio immediately when student interrupts (barge-in)."""
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break

    def stop(self) -> None:
        self._running = False
        self.interrupt()
        self._queue.put(None)

    def _worker(self) -> None:
        try:
            with sd.RawOutputStream(samplerate=self.sample_rate, channels=1, dtype="int16") as stream:
                while self._running:
                    chunk = self._queue.get()
                    if chunk is None:
                        break
                    if not self._muted:
                        stream.write(chunk)
        except Exception as exc:
            self.last_error = str(exc)
        finally:
            self._running = False
