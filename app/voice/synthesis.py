import io
import os
import re
import wave
from collections import OrderedDict
from contextlib import nullcontext
from pathlib import Path
from threading import Lock

from app.cognition.facts import FACTS


class Synthesizer:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.voice = self.loaded = None
        self.models = OrderedDict()
        self.manager = None
        self.lock = Lock()
        self.public_clips = OrderedDict()
        self.rate = float(os.getenv("GUTS_SPEECH_RATE", "1"))
        self.volume = float(os.getenv("GUTS_SPEECH_VOLUME", "1"))
        if not 0.5 <= self.rate <= 2 or not 0 <= self.volume <= 1:
            raise ValueError("Speech rate must be 0.5 to 2 and volume 0 to 1")

    def wav(self, text, *, delivery="neutral"):
        from app.cognition.guts_tutor import DELIVERY
        speed, gain = DELIVERY[delivery]
        from piper_tts import PiperVoice, SynthesisConfig

        from app.voice.teaching import plan

        spoken = plan(text)
        name = "hi_IN-pratham-medium" if spoken.hindi else "en_US-lessac-medium"
        key = "GUTS_HINDI_VOICE" if name.startswith("hi_") else "GUTS_ENGLISH_VOICE"
        name = os.getenv(key, name)
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", name):
            raise ValueError("Expected the filename stem of an installed Piper voice")
        path = self.directory / (name + ".onnx")
        if not path.exists():
            return None
        from app.education.ml_course import reusable
        public = text in FACTS.values() or text in reusable()
        key = (text, name, path.stat().st_mtime_ns, self.rate, self.volume, delivery) if public else None
        with self.lock, self.manager.track("speech") if self.manager else nullcontext():
            if key in self.public_clips:
                self.public_clips.move_to_end(key)
                return self.public_clips[key]
            if self.loaded != name:
                if name not in self.models:
                    self.models[name] = PiperVoice.load(path)
                self.models.move_to_end(name)
                self.voice = self.models[name]
                if len(self.models) > 2:
                    self.models.popitem(last=False)
                self.loaded = name
            result = io.BytesIO()
            with wave.open(result, "wb") as out:
                self.voice.synthesize_wav(
                    spoken.text,
                    out,
                    SynthesisConfig(length_scale=1 / (self.rate * spoken.pace * speed), volume=self.volume * gain),
                )
            clip = result.getvalue()
            if public and len(clip) <= 512_000:
                self.public_clips[key] = clip
                if len(self.public_clips) > 8:
                    self.public_clips.popitem(last=False)
            return clip
