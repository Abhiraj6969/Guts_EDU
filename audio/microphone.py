"""Continuous microphone audio capture with Voice-Activity-Detection (VAD) phrase capture."""

from __future__ import annotations

import asyncio
import io
import wave
import threading
from time import monotonic
from collections import deque
from typing import Callable
import numpy as np

try:
    import sounddevice as sd
    HAS_SD = True
except Exception:
    HAS_SD = False


def pcm16_to_wav(pcm_bytes: bytes, sample_rate: int = 16000) -> bytes:
    """Wrap raw 16kHz mono PCM16 bytes into a standard WAV container."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buf.getvalue()


class MicrophoneStream:
    """Streams 16kHz mono PCM16 chunks and detects spoken phrases via energy VAD."""

    def __init__(self, sample_rate: int = 16000, chunk_ms: int = 50) -> None:
        self.sample_rate = sample_rate
        self.chunk_frames = int(sample_rate * chunk_ms / 1000)
        self._running = False
        self._muted = False
        self.device = None
        self._stream = None
        self._generation = 0
        self.started_at = self.last_frame = None

        self.on_interrupt = None
        self.on_preview = None
        self._preview_mark = 0
        self._noise_floor = .0005
        self._onset = deque(maxlen=3)
        self._interrupted = False
        self.suppress_capture: Callable[[], bool] = lambda: False
        self.on_audio_chunk: Callable[[bytes, float], None] | None = None
        self.on_speech_phrase: Callable[[bytes], None] | None = None

        # Sensitive energy VAD calibrated for laptop mic arrays
        self._speaking = False
        self._silence_chunks = 0
        self._phrase_buf = bytearray()
        self._speech_threshold = 0.0025
        self._preroll = deque(maxlen=max(1, 150 // chunk_ms))
        self._voiced_frames = 0
        self._max_phrase_bytes = sample_rate * 2 * 18
        self.last_error = ""
        self._manual_lock = threading.Lock()
        self._manual_audio = None
        self._max_silence_chunks = max(1, 400 // chunk_ms)

    def input_devices(self):
        if not HAS_SD:
            return {}
        apis = sd.query_hostapis()
        return {f"{d['name']} ({apis[d['hostapi']]['name']}, {i})": i
                for i, d in enumerate(sd.query_devices()) if d["max_input_channels"] > 0}

    def begin_manual_phrase(self) -> None:
        with self._manual_lock:
            self._manual_audio = bytearray()

    def finish_manual_phrase(self) -> bytes:
        with self._manual_lock:
            raw = bytes(self._manual_audio or b"")
            self._manual_audio = None
        return pcm16_to_wav(raw, self.sample_rate) if len(raw) >= self.sample_rate // 3 else b""

    def set_muted(self, muted: bool) -> None:
        self._muted = muted
        if muted:
            self._speaking = False
            self._phrase_buf.clear()
            self._preroll.clear()
            self.finish_manual_phrase()

    def start(self, loop: asyncio.AbstractEventLoop | None = None) -> bool:
        if not HAS_SD:
            self.last_error = "Audio input support is unavailable."
            return False
        if self._running:
            return True
        self._generation += 1
        generation = self._generation
        self.last_frame = None
        self.started_at = monotonic()
        self.last_error = ""
        self._interrupted = False
        self._noise_floor = .0005
        self._running = True

        def current():
            return generation == self._generation and self._running and not self._muted

        def deliver(callback, *args):
            if current():
                callback(*args)

        chunks = deque(maxlen=8)
        dispatch_lock = threading.Lock()
        scheduled = False

        def flush():
            nonlocal scheduled
            with dispatch_lock:
                batch = list(chunks)
                chunks.clear()
                scheduled = False
            if current() and self.on_audio_chunk:
                for pcm,level in batch:
                    self.on_audio_chunk(pcm,level)

        def _dispatch_chunk(pcm: bytes, level: float) -> None:
            nonlocal scheduled
            if self.on_audio_chunk:
                if loop:
                    with dispatch_lock:
                        chunks.append((pcm,level))
                        if not scheduled:
                            scheduled=True
                            loop.call_soon_threadsafe(flush)
                else:
                    self.on_audio_chunk(pcm, level)

        def _dispatch_phrase(wav_bytes: bytes) -> None:
            if self.on_speech_phrase:
                if loop:
                    loop.call_soon_threadsafe(deliver, self.on_speech_phrase, wav_bytes)
                else:
                    self.on_speech_phrase(wav_bytes)

        def _callback(indata, frames, time_info, status):
            if not current():
                return
            self.last_frame = monotonic()
            pcm = (indata[:, 0] * 32767.0).astype(np.int16).tobytes()
            rms = float(np.sqrt(np.mean(np.square(indata[:, 0]))))
            if self.suppress_capture() and not self._interrupted:
                if not self.on_interrupt or rms < 0.045:
                    self._onset.clear()
                    self._phrase_buf.clear()
                    self._preroll.clear()
                    self._voiced_frames = 0
                    self._speaking = False
                    return
                self._onset.append(pcm)
                if len(self._onset) < self._onset.maxlen:
                    return
                self._interrupted = True
                self._phrase_buf = bytearray(b"".join(list(self._onset)[:-1]))
                self._onset.clear()
                if loop:
                    loop.call_soon_threadsafe(deliver, self.on_interrupt)
                else:
                    self.on_interrupt()
            elif not self.suppress_capture():
                self._interrupted = False
                self._onset.clear()
            level = min(1.0, rms * 28.0)
            _dispatch_chunk(pcm, level)

            with self._manual_lock:
                if self._manual_audio is not None:
                    space = self._max_phrase_bytes - len(self._manual_audio)
                    self._manual_audio.extend(pcm[:space])
                    self._phrase_buf.clear()
                    self._preroll.clear()
                    self._voiced_frames = 0
                    self._speaking = False
                    return
            threshold = max(self._speech_threshold,min(.015,self._noise_floor*3))
            if rms >= threshold:
                if not self._speaking:
                    for previous in self._preroll:
                        self._phrase_buf.extend(previous)
                    self._preroll.clear()
                    self._voiced_frames = 0
                    self._preview_mark = 0
                self._voiced_frames += frames
                self._speaking = True
                self._silence_chunks = 0
                self._phrase_buf.extend(pcm)
                size = len(self._phrase_buf)
                if self.on_preview and size-self._preview_mark >= self.sample_rate*4:
                    self._preview_mark = size
                    preview = pcm16_to_wav(bytes(self._phrase_buf),self.sample_rate)
                    if loop:
                        loop.call_soon_threadsafe(deliver, self.on_preview, preview)
                    else:
                        self.on_preview(preview)
                if size >= self._max_phrase_bytes:
                    _dispatch_phrase(pcm16_to_wav(bytes(self._phrase_buf), self.sample_rate))
                    self._phrase_buf.clear()
                    self._speaking = False
            elif self._speaking:
                self._phrase_buf.extend(pcm)
                self._silence_chunks += 1
                if self._silence_chunks >= self._max_silence_chunks:
                    if self._voiced_frames >= self.sample_rate * .10:
                        wav_bytes = pcm16_to_wav(bytes(self._phrase_buf), self.sample_rate)
                        _dispatch_phrase(wav_bytes)
                    self._speaking = False
                    self._silence_chunks = 0
                    self._phrase_buf.clear()

            else:
                self._noise_floor = .95*self._noise_floor+.05*rms
                self._preroll.append(pcm)

        try:
            self._stream = sd.InputStream(
                device=self.device,
                samplerate=self.sample_rate,
                channels=1,
                dtype="float32",
                blocksize=self.chunk_frames,
                callback=_callback,
            )
            self._stream.start()
            return True
        except Exception as exc:
            self.last_error = str(exc)
            self.stop()
            self._running = False
            return False

    def status(self):
        if not self._running:
            return "UNAVAILABLE" if self.last_error else "OFF"
        if self._muted:
            return "OFF"
        if monotonic() - (self.last_frame or self.started_at) > 2:
            self.last_error = "No microphone frames. Check the input device and Windows microphone access."
            return "ERROR"
        if self.last_frame is None:
            return "INITIALIZING"
        return "USER_SPEAKING" if self._speaking else "LISTENING"

    def stop(self) -> None:
        self._running = False
        self._generation += 1
        if self._stream is not None:
            try:
                self._stream.stop()
            except Exception as exc:
                self.last_error = str(exc)
            try:
                self._stream.close()
            except Exception as exc:
                self.last_error = str(exc)
            self._stream = None
        self._preroll.clear()
        self._onset.clear()
        self.finish_manual_phrase()
        self._phrase_buf.clear()
        self._speaking = False
        self.last_frame = None
