"""Neural lesson narration with interruptible in-memory playback."""
from __future__ import annotations

import asyncio
from collections import deque
import re
import time

import aiohttp
import edge_tts
from PySide6.QtCore import QBuffer, QIODevice, QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtTextToSpeech import QTextToSpeech, QVoice

from app.education.speech_delivery import MATH_PRONUNCIATION, SpeechChunk, SpeechRate


VOICE_MAP: dict[tuple[str, str], str] = {
    ("Female", "Indian (Hinglish)"): "en-IN-NeerjaNeural",
    ("Male", "Indian (Hinglish)"): "en-IN-PrabhatNeural",
    ("Neutral", "Indian (Hinglish)"): "en-IN-NeerjaNeural",
    ("Female", "Hindi"): "hi-IN-SwaraNeural",
    ("Male", "Hindi"): "hi-IN-MadhurNeural",
    ("Neutral", "Hindi"): "hi-IN-SwaraNeural",
    ("Female", "US English"): "en-US-JennyNeural",
    ("Male", "US English"): "en-US-AndrewNeural",
    ("Neutral", "US English"): "en-US-AriaNeural",
    ("Female", "UK English"): "en-GB-SoniaNeural",
    ("Male", "UK English"): "en-GB-RyanNeural",
    ("Neutral", "UK English"): "en-GB-SoniaNeural",
}


class SpeakingEngine:
    def __init__(self, gender="Female", accent="Indian (Hinglish)", rate=1, schedule=asyncio.ensure_future):
        self.schedule = schedule
        self.native = QTextToSpeech()
        self.output = QAudioOutput()
        self.player = QMediaPlayer()
        self.player.setAudioOutput(self.output)
        self.player.mediaStatusChanged.connect(self._media_status)
        self.player.errorOccurred.connect(self._media_error)
        self.native.stateChanged.connect(self._native_status)
        self.pending = deque()
        self.task = None
        self.finished = None
        self.buffer = None
        self.using_native = False
        from app.voice.synthesis import Synthesizer
        from core.config import get_data_dir, get_app_root
        voices=get_data_dir() / 'voices'
        if not voices.exists() and (get_app_root() / 'bundled_voices').is_dir():
            voices=get_app_root() / 'bundled_voices'
        self.synthesizer = Synthesizer(voices)
        self.narrator = None
        self.caption = None
        self.on_failure = None
        self.voice_retry = 0
        self.retry_after = 0.0
        self._muted = False
        self.native.setVolume(self.synthesizer.volume)
        self.native.setRate(max(-1,min(1,self.synthesizer.rate-1)))
        self.set_voice_profile(gender, accent)
        
        # Enhanced speech delivery integration
        self.current_chunks: list[SpeechChunk] = []
        self.current_chunk_index = 0
        self.chunk_callbacks: dict[str, list] = {
            'on_chunk_start': [],
            'on_chunk_end': [],
        }
        self.adaptive_pace = {"speed_factor": 1.0, "pause_factor": 1.0}

    def set_voice_profile(self, gender, accent):
        self.gender, self.accent = gender, accent
        target = QVoice.Gender.Male if gender == "Male" else QVoice.Gender.Female
        voices = self.native.availableVoices()
        language = "hi" if accent == "Hindi" else "en"
        candidates = [v for v in voices if v.locale().name().startswith(language)]
        if candidates:
            self.native.setVoice(next((v for v in candidates if v.gender() == target), candidates[0]))

    def get_voice_name(self):
        return VOICE_MAP.get((self.gender, self.accent), "en-IN-NeerjaNeural")

    @property
    def speaking(self):
        return self.task is not None

    @property
    def muted(self):
        return self._muted

    def set_muted(self, muted):
        self._muted = muted
        if muted:
            self.stop_speaking()

    def speak(self, text, on_start=None, on_done=None, *, delivery="neutral"):
        """Speak text with optional math preprocessing."""
        # Preprocess math expressions
        processed_text = self._preprocess_math(text)
        clean = re.sub(r"[*#`]", "", processed_text).strip()
        if not clean or self._muted:
            if on_done:
                on_done()
            return
        self.pending.append((clean, on_start, on_done, delivery))
        if self.task is None:
            self.task = self.schedule(self._drain())

    def _preprocess_math(self, text: str) -> str:
        """Convert LaTeX math to spoken form."""
        return MATH_PRONUNCIATION.convert(text)

    def after_pending(self, callback):
        if self.task is None:
            callback()
        else:
            self.pending.append((None, None, callback, "neutral"))

    def _resolve(self, ok):
        if self.finished and not self.finished.done():
            self.finished.set_result(ok)

    def _media_status(self, status):
        if not self.using_native and status == QMediaPlayer.MediaStatus.EndOfMedia:
            self._resolve(True)

    def _media_error(self, error, message):
        if not self.using_native:
            self._resolve(False)

    def _native_status(self, state):
        if self.using_native and state in (QTextToSpeech.State.Ready, QTextToSpeech.State.Error):
            self._resolve(state == QTextToSpeech.State.Ready)

    async def _neural_audio(self, text):
        audio = bytearray()
        voice = self.get_voice_name()
        if re.search(r"[\u0900-\u097f]", text):
            voice = VOICE_MAP.get((self.gender, "Hindi"), "hi-IN-SwaraNeural")
        speech = edge_tts.Communicate(text, voice, rate="+2%", pitch="-1Hz")
        async for packet in speech.stream():
            if packet["type"] == "audio":
                audio.extend(packet["data"])
        if not audio:
            raise ValueError("Empty voice response")
        return bytes(audio)

    async def _prepare(self, text, delivery="neutral"):
        if self.narrator and time.monotonic() >= self.voice_retry:
            try:
                return await asyncio.wait_for(self.narrator(text), 5), "lesson.wav"
            except Exception:
                self.voice_retry = time.monotonic() + 120
        if time.monotonic() >= self.retry_after:
            try:
                return await asyncio.wait_for(self._neural_audio(text), 10), "lesson.mp3"
            except (aiohttp.ClientError, edge_tts.exceptions.EdgeTTSException, OSError, RuntimeError, ValueError, asyncio.TimeoutError):
                self.retry_after = time.monotonic() + 30
        try:
            audio = await asyncio.to_thread(self.synthesizer.wav, text, delivery=delivery)
            return (audio, 'lesson.wav') if audio else None
        except (OSError, RuntimeError, ValueError, ImportError):
            return None

    async def _play(self, text, prepared):
        if prepared:
            try:
                audio, filename = prepared
                self.buffer = QBuffer()
                self.buffer.setData(audio)
                self.buffer.open(QIODevice.OpenModeFlag.ReadOnly)
                self.finished = asyncio.get_running_loop().create_future()
                self.player.setSourceDevice(self.buffer, QUrl(filename))
                self.player.play()
                if await asyncio.wait_for(self.finished, max(15, len(text) / 6 + 12)):
                    return True
            except (aiohttp.ClientError, edge_tts.exceptions.EdgeTTSException, OSError, RuntimeError, ValueError, asyncio.TimeoutError):
                pass
            finally:
                if self.task is asyncio.current_task():
                    self._release_audio()
            self.retry_after = time.monotonic() + 30
        if self.native.state() != QTextToSpeech.State.Error:
            self.using_native = True
            self.finished = asyncio.get_running_loop().create_future()
            self.native.say(text)
            try:
                return await asyncio.wait_for(self.finished, max(15, len(text) / 6 + 12))
            except asyncio.TimeoutError:
                self.native.stop()
            finally:
                self.using_native = False
        return False

    def set_adaptive_pace(self, speed_factor: float, pause_factor: float):
        """Set adaptive pacing parameters."""
        self.adaptive_pace = {
            "speed_factor": max(0.5, min(2.0, speed_factor)),
            "pause_factor": max(0.5, min(2.0, pause_factor)),
        }
        # Adjust native TTS rate
        base_rate = self.synthesizer.rate - 1
        adjusted_rate = base_rate * speed_factor
        self.native.setRate(max(-1, min(1, adjusted_rate)))

    def speak_chunks(self, chunks: list[SpeechChunk], on_done=None):
        """Speak a list of SpeechChunks with adaptive pacing."""
        self.current_chunks = chunks
        self.current_chunk_index = 0
        self._speak_next_chunk(on_done)

    def _speak_next_chunk(self, final_callback=None):
        if self.current_chunk_index >= len(self.current_chunks):
            if final_callback:
                final_callback()
            return

        chunk = self.current_chunks[self.current_chunk_index]
        
        # Trigger chunk start callbacks
        for cb in self.chunk_callbacks.get('on_chunk_start', []):
            cb(chunk, self.current_chunk_index)
        
        # Apply adaptive pacing
        speed = chunk.rate_wpm / 130.0 * self.adaptive_pace["speed_factor"]
        pause_ms = chunk.pause_after_ms * self.adaptive_pace["pause_factor"]
        
        # Adjust rate for this chunk
        base_rate = self.synthesizer.rate - 1
        self.native.setRate(max(-1, min(1, base_rate * speed)))
        
        # Speak the chunk
        def chunk_done():
            # Trigger chunk end callbacks
            for cb in self.chunk_callbacks.get('on_chunk_end', []):
                cb(chunk, self.current_chunk_index)
            
            self.current_chunk_index += 1
            # Add pause before next chunk
            if self.current_chunk_index < len(self.current_chunks):
                asyncio.get_event_loop().call_later(
                    pause_ms / 1000.0, 
                    lambda: self._speak_next_chunk(final_callback)
                )
            else:
                if final_callback:
                    final_callback()
        
        self.speak(chunk.text, on_done=chunk_done)

    def register_chunk_callback(self, event: str, callback):
        if event in self.chunk_callbacks:
            self.chunk_callbacks[event].append(callback)

    async def _drain(self):
        try:
            while self.pending:
                text, start, done, delivery = self.pending.popleft()
                if text is None:
                    done()
                    continue
                if self.caption:
                    self.caption(text)
                if start:
                    start()
                sentences = re.split(r"(?<=[.!?\u0964])\s+|\n+", text)
                chunks = []
                for sentence in sentences:
                    for word in sentence.split():
                        if not chunks or len(chunks[-1]) + len(word) >= 380:
                            chunks.append(word)
                        else:
                            chunks[-1] = (chunks[-1] + " " + word).lstrip()
                    if chunks and len(chunks[-1]) >= 220:
                        chunks.append("")
                chunks = [chunk for chunk in chunks if chunk]
                upcoming = asyncio.create_task(self._prepare(chunks[0], delivery))
                try:
                    for index, chunk in enumerate(chunks):
                        prepared = await upcoming
                        if index + 1 < len(chunks):
                            upcoming = asyncio.create_task(self._prepare(chunks[index + 1], delivery))
                        if not await self._play(chunk, prepared):
                            self.pending.clear()
                            if self.on_failure:
                                self.on_failure("I couldn't play that reply. Check the Windows output and speaker volume. The reply is in the transcript.")
                            return
                finally:
                    if not upcoming.done():
                        upcoming.cancel()
                    await asyncio.gather(upcoming, return_exceptions=True)
                if done and self.task is asyncio.current_task():
                    done()
        finally:
            if self.task is asyncio.current_task():
                self.task = None

    def _release_audio(self):
        self.player.stop()
        self.player.setSource(QUrl())
        self.buffer = None

    def stop_speaking(self):
        self.pending.clear()
        task, self.task = self.task, None
        if task:
            task.cancel()
        self.finished = None
        self.using_native = False
        self.native.stop()
        self._release_audio()
        self.current_chunks = []
        self.current_chunk_index = 0

    def shutdown(self):
        self.stop_speaking()
