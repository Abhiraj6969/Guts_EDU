"""Transcribe final WAV utterances locally. Model assets are installed during setup."""

import os
import re
import wave
from io import BytesIO
from threading import Lock
from contextlib import nullcontext

import numpy as np


class UncertainSpeech(RuntimeError):
    """Voiced input was detected but could not be transcribed reliably."""


def academic_spelling(text, vocabulary):
    """Correct only unambiguous c/k variants against whole technical terms."""
    terms = ("economics", "calculus", "computer", "mechanics", "optics", "chemistry",
             "communication", "networking", "microeconomics", *vocabulary)
    def fix(match):
        word = match[0].casefold()
        matches = {t.casefold() for t in terms if t.casefold().replace("c","k")==word.replace("c","k")}
        return next(iter(matches)) if len(matches)==1 else match[0]
    return re.sub(r"\b[a-zA-Z]{6,}\b", fix, text)


def topic_supported(subject, transcript):
    """Require lexical evidence from the unprompted pass for every subject word."""
    def tokens(s):
        return [w.removesuffix("s") if len(w) >= 6 and not w.endswith("ss") else w
                for w in re.findall(r"[a-z0-9]+", s.casefold())]
    words, original = tokens(subject), tokens(transcript)
    if not words or len("".join(words)) < 2:
        return False
    if any(original[i:i+len(words)] == words for i in range(len(original))):
        return True
    # Restrict phonetic recovery to a long, single subject in the same position.
    # A generic prompt must never supply a missing acronym or change a number.
    if (len(words) != 1 or len(words[0]) < 7 or not words[0].isalpha()
            or len(original) < 2 or original[0] not in {"much","munch","mudge","mujhe"}):
        return False
    def skeleton(word):
        return re.sub("[aeiou]", "", word.replace("c", "k"))
    key, heard = skeleton(words[0]), skeleton(original[1])
    return len(key) >= 4 and (key == heard or (words[0][0] in "aeiou" and heard == "g"+key))


def checked_transcript(segments, multilingual, duration):
    segments = list(segments)
    text = " ".join(s.text.strip() for s in segments).strip()
    if not multilingual or not text:
        return text
    if not any(char.isalnum() for char in text):
        raise UncertainSpeech("Please repeat the question or type it. Aap dobara bol sakte hain?")
    words = text.casefold().strip(" .?!।").split()
    if words and (all(s.avg_logprob < -1 or s.no_speech_prob > .75 for s in segments)
                  or (duration >= 1.2 and " ".join(words) in {"अध्ययन", "अध्यन", "english technical terms", "हिंदी अध्ययन"})):
        raise UncertainSpeech("Please repeat the question or type it. Aap dobara bol sakte hain?")
    return text


def language_hint(profile_language):
    return {"English": "en", "Hindi": "hi", "Hinglish": "mixed"}.get(profile_language)


class Recognizer:
    def __init__(self):
        self.model = None
        self.model_name = None
        self.small_missing = False
        self.manager = None
        self.lock = Lock()

    def transcribe(self, audio, language=None, vocabulary=()):
        with self.lock, (self.manager.track("asr") if self.manager else nullcontext()):
            try:
                explicit = os.getenv("GUTS_WHISPER_MODEL")
                preferred = explicit or ("small" if language in ("hi","mixed") and not self.small_missing else "base")
                if self.model is None or (self.model_name is not None and self.model_name != preferred):
                    from faster_whisper import WhisperModel
                    options = dict(device="cpu", compute_type="int8",cpu_threads=4,local_files_only=True)
                    try:
                        loaded=WhisperModel(preferred,**options)
                    except (OSError,RuntimeError,ValueError):
                        if explicit or preferred!="small":
                            raise
                        self.small_missing=True
                        preferred="base"
                        loaded=WhisperModel(preferred,**options)
                    self.model=loaded
                    self.model_name=preferred
                    if self.manager and hasattr(self.manager,"capabilities"):
                        self.manager.capabilities["asr"]=preferred
                with wave.open(BytesIO(audio), "rb") as wav:
                    rate = wav.getframerate()
                    if (
                        wav.getnchannels() != 1
                        or wav.getsampwidth() != 2
                        or not 8000 <= rate <= 48000
                        or wav.getnframes() > rate * 30
                    ):
                        raise ValueError("Expected mono PCM16 audio up to 30 seconds")
                    samples = (
                        np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype("float32") / 32768
                    )
                if len(samples) == 0:
                    return ""
                if rate != 16000:
                    samples = np.interp(
                        np.arange(0, len(samples), rate / 16000), np.arange(len(samples)), samples
                    ).astype("float32")
                mixed = language == "mixed"
                multilingual = language in ("mixed","hi")
                # A brief Hindi command can otherwise trigger repeated sampling of
                # hundreds of digits. Keep longer dictation and auto-detection unchanged.
                short_hindi = language == "hi" and len(samples) <= 4 * 16000
                if language == "mixed":
                    detected, confidence, _ = self.model.detect_language(audio=samples[: 16000 * 8])
                    language = "en" if detected == "en" and confidence >= 0.85 else "hi"
                segments, _ = self.model.transcribe(
                    samples,
                    language=language,
                    task="transcribe",
                    beam_size=3 if language == "hi" and self.model_name!="small" else 1,
                    hotwords=", ".join(w for w in vocabulary[:12] if re.fullmatch(r"[\w -]{1,32}",w)) or None,
                    vad_filter=True,
                    condition_on_previous_text=False,
                    **({"temperature": 0.0, "max_new_tokens": 80} if short_hindi else {}),
                )
                segments = list(segments)
                if short_hindi and (sum(len(s.tokens) for s in segments) >= 76
                        or sum(len(s.text.split()) for s in segments) > max(10, len(samples)/2000)):
                    raise UncertainSpeech("Please repeat the question or type it.")
                try:
                    text = checked_transcript(segments,multilingual,len(samples)/16000)
                except UncertainSpeech:
                    # Low confidence can affect a single inflection of a technical name.
                    raw = " ".join(s.text.strip() for s in segments)
                    if not (mixed and re.match(r"^(?:much|munch|mudge|mujhe)\b", raw, re.I)
                            and all(s.no_speech_prob < .5 for s in segments)):
                        raise
                    text = raw
                if multilingual and text and re.search(r"[\u0600-\u06ff]", text) and not re.search(r"[a-zA-Z\u0900-\u097f]", text):
                    raise UncertainSpeech("I could not identify the language. Please repeat or type the topic.")
                if mixed and text:
                    from app.cognition.study_intent import ConversationWindow, learning_goal
                    if (ConversationWindow().clarify_spoken_goal(text)
                            and not re.search(r"\b(?:mat|don't|stop|cancel|never|not|nahi\s+(?:padh|seekh)\w*)\b", text, re.I)):
                        # A language prompt can invent a command. Require the same subject
                        # in the unprompted transcript and an explicit learning verb.
                        try:
                            retry, _ = self.model.transcribe(
                                samples, language="en", task="transcribe", beam_size=3,
                                initial_prompt="Mujhe padhna hai. Mujhe seekhna hai. Basic se samjhao. Hinglish mein English terms.",
                                vad_filter=True, condition_on_previous_text=False)
                            retry = list(retry)
                            candidate = academic_spelling(checked_transcript(retry, True, len(samples)/16000), vocabulary)
                            goal = learning_goal(candidate)
                            if (goal and re.match(r"^mujhe\b", candidate, re.I)
                                    and re.search(r"\b(?:padh|seekh|sikh)\w+ hai[n]?\b", candidate, re.I)
                                    and not re.search(r"\b(?:nahi[n]?|mat|na hai)\s+(?:padh|seekh|sikh)(?!a\b)",candidate,re.I)
                                    and (goal.subject.casefold() in text.casefold()
                                         or all(s.avg_logprob > -.7 for s in retry))
                                    and not re.search(r"\b(?:nahai|nahi|nahin|not|mat)\b.{0,8}\bp[ae]d",text,re.I)
                                    and topic_supported(goal.subject, text)):
                                return candidate
                        except (RuntimeError, ValueError):
                            pass
                return checked_transcript(segments,multilingual,len(samples)/16000)
            except UncertainSpeech:
                raise
            except (wave.Error, EOFError, ImportError, OSError, ValueError, RuntimeError) as exc:
                raise RuntimeError(
                    "Local transcription is unavailable. Check the Whisper installation or type your question."
                ) from exc
