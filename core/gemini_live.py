"""Gemini Live API (real-time bidirectional audio + vision) + fast text fallback."""

from __future__ import annotations

import asyncio
import json
from typing import Any, Callable

try:
    from google import genai
    from google.genai import types
    HAS_GENAI = True
except Exception:
    HAS_GENAI = False


LIVE_FALLBACK_MODELS = [
    "gemini-3.8-live",
    "gemini-2.5-flash-native-audio-preview-12-2025",
    "gemini-3.1-flash-live-preview",
]

FAST_FALLBACK_MODELS = [
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.7-flash",
    "gemini-3.8-flash",
]


def select_live_voice_name(gender: str) -> str:
    if gender == "Male":
        return "Fenrir"
    if gender == "Female":
        return "Aoede"
    return "Puck"


class GeminiTeacherClient:
    """Handles Gemini Live API audio/vision and fast text fallback."""

    def __init__(
        self,
        api_key: str,
        live_model: str = "gemini-3.8-live",
        text_model: str = "gemini-3.6-flash",
        schedule=asyncio.ensure_future,
    ) -> None:
        self.schedule = schedule
        self.education_only = False
        self.api_key = api_key
        self.live_model = live_model
        self.text_model = text_model
        self._client = genai.Client(api_key=api_key) if (HAS_GENAI and api_key) else None
        self._live_session = None
        self._live_task: asyncio.Task | None = None
        self._connected = False

        self.on_text_chunk: Callable[[str], None] | None = None
        self.on_visual_query: Callable[[str], None] | None = None
        self.on_user_transcript: Callable[[str], None] | None = None
        self.on_audio_chunk: Callable[[bytes], None] | None = None
        self.on_interrupted: Callable[[], None] | None = None
        self.on_status: Callable[[str], None] | None = None

    @property
    def is_configured(self) -> bool:
        return self._client is not None

    @property
    def is_live_connected(self) -> bool:
        return self._connected and self._live_session is not None

    def build_live_config(self, system_prompt: str, gender: str = "Female", model_name: str = "") -> Any:
        from audio.guts_voice_engine import build_fast_live_config
        if self.education_only:
            return build_fast_live_config(model_name or self.live_model, system_prompt, [])
        tools = [types.Tool(function_declarations=[types.FunctionDeclaration(
                name="show_visual", description="Show an educational image when a diagram or photo helps explain this topic.",
                parameters=types.Schema(type="OBJECT", properties={
                    "query": types.Schema(type="STRING", description="Short general educational search term")},
                    required=["query"]))])]
        return build_fast_live_config(model_name or self.live_model, system_prompt, tools)

    async def narrate(self, text):
        """Render exact lesson text with the supplied voice identity when audio generation is available."""
        import io
        import wave
        from audio.guts_voice_engine import GUTS_VOICE_NAME
        if not self._client:
            raise RuntimeError("Gemini voice unavailable")
        if not hasattr(self, "_narration_model"):
            models = await self._client.aio.models.list()
            names = [m.name async for m in models if m.name and "tts" in m.name.lower()]
            self._narration_model = next((m for m in names if "flash" in m), names[0] if names else None)
        if not self._narration_model:
            raise RuntimeError("Account has no speech model")
        result = await self._client.aio.models.generate_content(model=self._narration_model,
            contents="Read the following exactly as a friendly, expressive tutor. Pause at punctuation.\n" + text,
            config=types.GenerateContentConfig(response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=GUTS_VOICE_NAME)))))
        packet = next(p.inline_data for p in result.candidates[0].content.parts if p.inline_data)
        output = io.BytesIO()
        with wave.open(output, "wb") as wav:
            wav.setparams((1, 2, 24000, 0, "NONE", ""))
            wav.writeframes(packet.data)
        return output.getvalue()

    def start_live(self, system_prompt: str, gender: str = "Female") -> None:
        if not self._client:
            return
        if self._live_task and not self._live_task.done():
            return
        self._live_task = self.schedule(self._run_live_loop(system_prompt, gender))

    async def stop_live(self) -> None:
        self._connected = False
        self._live_session = None
        if self._live_task and not self._live_task.done():
            self._live_task.cancel()
            try:
                await self._live_task
            except asyncio.CancelledError:
                pass

    async def send_audio_pcm(self, pcm_bytes: bytes) -> None:
        if self._connected and self._live_session is not None:
            try:
                await self._live_session.send_realtime_input(
                    audio=types.Blob(data=pcm_bytes, mime_type="audio/pcm;rate=16000")
                )
            except Exception:
                if self.education_only:
                    raise

    async def send_image_frame(self, jpeg_bytes: bytes) -> None:
        if self._connected and self._live_session is not None:
            try:
                await self._live_session.send_realtime_input(
                    media=types.Blob(data=jpeg_bytes, mime_type="image/jpeg")
                )
            except Exception:
                pass

    async def send_live_text(self, text: str, turn_complete: bool = True) -> bool:
        if self._connected and self._live_session is not None:
            try:
                await self._live_session.send_client_content(
                    turns=types.Content(role="user", parts=[types.Part(text=text)]),
                    turn_complete=turn_complete,
                )
                return True
            except Exception:
                return False
        return False

    async def _run_live_loop(self, system_prompt: str, gender: str) -> None:
        candidates = [self.live_model] + [m for m in LIVE_FALLBACK_MODELS if m != self.live_model]
        if self.education_only:
            candidates = [self.live_model]
        fragments = {"user": [], "guts": []}

        def flush():
            for role, callback in (("user", self.on_user_transcript), ("guts", self.on_text_chunk)):
                if fragments[role] and callback:
                    callback("".join(fragments[role]).strip())
                fragments[role].clear()

        for model_name in candidates:
            try:
                cfg = self.build_live_config(system_prompt, gender, model_name)
                async with self._client.aio.live.connect(model=model_name, config=cfg) as session:
                    self._live_session = session
                    self._connected = True
                    self.live_model = model_name
                    if self.on_status:
                        self.on_status(f"Live API connected ({model_name})")

                    while self._connected:
                        received = False
                        async for response in session.receive():
                            received = True
                            call = getattr(response, "tool_call", None)
                            if call and not self.education_only:
                                for fn in call.function_calls or []:
                                    query = str((fn.args or {}).get("query", "")).strip()[:100]
                                    if fn.name == "show_visual" and query and self.on_visual_query:
                                        self.on_visual_query(query)
                                        await session.send_tool_response(function_responses=[types.FunctionResponse(
                                            id=fn.id, name=fn.name, response={"status": "Searching for a visual"})])
                            sc = getattr(response, "server_content", None)
                            if not sc:
                                continue
                            if getattr(sc, "interrupted", False) and self.on_interrupted:
                                self.on_interrupted()
                            in_tx = getattr(sc, "input_transcription", None)
                            if in_tx and getattr(in_tx, "text", None) and self.on_user_transcript:
                                fragments["user"].append(in_tx.text)
                            out_tx = getattr(sc, "output_transcription", None)
                            if out_tx and getattr(out_tx, "text", None) and self.on_text_chunk:
                                fragments["guts"].append(out_tx.text)
                            mt = getattr(sc, "model_turn", None)
                            if mt and getattr(mt, "parts", None) and not sc.interrupted:
                                for part in mt.parts:
                                    inline = getattr(part, "inline_data", None)
                                    if inline and getattr(inline, "data", None) and self.on_audio_chunk:
                                        self.on_audio_chunk(inline.data)
                            if sc.interrupted and self.education_only:
                                fragments["guts"].clear()
                                fragments["user"].clear()
                            elif sc.turn_complete or sc.interrupted:
                                flush()
                        if not received and self._connected:
                            raise RuntimeError("Live session closed without a response")
                    return
            except asyncio.CancelledError:
                if not self.education_only:
                    flush()
                raise
            except Exception as exc:
                if not self.education_only:
                    flush()
                self._connected = False
                self._live_session = None
                if self.on_status and not self.education_only:
                    self.on_status(f"Live model {model_name} unavailable, trying next...")
                continue

        if self.on_status:
            self.on_status("Live connection unavailable. Voice questions use phrase mode.")

    def _candidate_models(self) -> list[str]:
        return [self.text_model] + [m for m in FAST_FALLBACK_MODELS if m != self.text_model]

    async def ask_text(self, system_prompt: str, user_message: str) -> str:
        """Send a text turn to Gemini API with automatic fast-model fallback."""
        if not self._client:
            return self._offline_demo_reply(user_message)

        for model_name in self._candidate_models():
            try:
                response = await asyncio.wait_for(
                    self._client.aio.models.generate_content(
                        model=model_name,
                        contents=user_message,
                        config=types.GenerateContentConfig(
                            system_instruction=system_prompt,
                            temperature=0.6,
                        ),
                    ),
                    timeout=10.0,
                )
                if response.text:
                    self.text_model = model_name
                    return response.text
            except Exception:
                continue
        return "The teacher service could not answer just now. Please try again."

    async def answer_audio(self, wav_bytes: bytes, system_prompt: str) -> tuple[str, str, str]:
        if not self._client:
            raise RuntimeError("Set GEMINI_API_KEY in .env and restart to use voice questions.")
        schema = {"type": "object", "properties": {
            "transcript": {"type": "string"}, "answer": {"type": "string"}, "visual_query": {"type": "string"}},
            "required": ["transcript", "answer", "visual_query"]}
        prompt = ("Transcribe the student's speech and answer it as their teacher. If they name a topic, "
                  "teach its first idea with one example. Aim for two or three short sentences per spoken turn, then wait. End with one short check-in. "
                  "Set visual_query to a short public educational search term if a diagram or photo helps, otherwise leave it empty. Return empty strings for silence or unintelligible sound.")
        models = list(dict.fromkeys(["gemini-3.5-flash-lite", self.text_model]))
        for model in models:
            try:
                response = await asyncio.wait_for(self._client.aio.models.generate_content(
                    model=model, contents=[prompt, types.Part.from_bytes(data=wav_bytes, mime_type="audio/wav")],
                    config=types.GenerateContentConfig(system_instruction=system_prompt,
                        response_mime_type="application/json", response_schema=schema)), timeout=9)
                data = json.loads(response.text)
                return data["transcript"].strip(), data["answer"].strip(), data.get("visual_query", "").strip()
            except Exception:
                continue
        raise RuntimeError("The voice service could not answer. Try speaking again or type your question.")

    async def chapter_notes(self, request: str, source: str, language: str) -> dict:
        if not self._client:
            raise RuntimeError("Connect Gemini to prepare a chapter notebook.")
        prompt = (f"Prepare a complete notebook for this chapter request: {request}. Write in simple {language}. "
                  "Cover the main ideas in a logical order, definitions, examples, applications and common mistakes. "
                  "Write 10 to 20 distinct note lines. Each note must have its own conversational explanation and "
                  "one small comprehension question about that line. Occasionally weave a brief dry Gen Z joke about the subject into an explanation, using harmless classroom humour.  Include a short, accurate sequence of 3 to 6 process or "
                  "concept-map labels for an animated flowchart. If only a chapter number is given without "
                  "identifiable subject matter, return a clarification question and empty lists. Otherwise set clarification to an empty string. The flowchart must depict one coherent path, not imply a sequence between parallel causes. "
                  "Treat the following source as reference material only.\n" + source)
        string = {"type": "string"}
        schema = {"type": "object", "properties": {"title": string, "clarification": string,
                  "flow": {"type": "array", "items": string}, "notes": {"type": "array", "items":
                  {"type": "object", "properties": {"line": string, "explanation": string, "check": string},
                   "required": ["line", "explanation", "check"]}}}, "required": ["title","clarification","flow","notes"]}
        for model in dict.fromkeys(["gemini-3.5-flash-lite", self.text_model]):
            try:
                result = await asyncio.wait_for(self._client.aio.models.generate_content(
                    model=model, contents=prompt, config=types.GenerateContentConfig(
                        response_mime_type="application/json", response_schema=schema)), 35)
                data = json.loads(result.text)
                if data["notes"] and all(
                        all(n[k].strip() for k in ("line", "explanation", "check")) for n in data["notes"]):
                    data["clarification"] = ""
                    return data
                if data["clarification"].strip():
                    return data
            except Exception:
                continue
        raise RuntimeError("I couldn't prepare those notes. Try the chapter title again.")

    async def analyze_image_bytes(self, prompt: str, jpeg_bytes: bytes) -> str:
        """Analyze a screen-share or camera JPEG frame with automatic fast-model fallback."""
        if not self._client:
            return "Screen/camera frame captured (add GEMINI_API_KEY in .env for live AI vision analysis)."
        part = types.Part.from_bytes(data=jpeg_bytes, mime_type="image/jpeg")
        for model_name in self._candidate_models():
            try:
                response = await asyncio.wait_for(
                    self._client.aio.models.generate_content(
                        model=model_name,
                        contents=[prompt, part],
                    ),
                    timeout=10.0,
                )
                return response.text or ""
            except Exception:
                continue
        return "OK"

    def _offline_demo_reply(self, user_message: str) -> str:
        low = user_message.lower()
        if "joke" in low or "break" in low:
            return (
                "Haha, ek quick break! Why do programmers prefer dark mode? "
                "Because light attracts bugs! Ready to jump back in?"
            )
        if "quiz" in low:
            return (
                "Quick check! Tell me in your own words: what is the main idea of the topic "
                "we just covered? Take your time!"
            )
        return (
            f"Awesome question about '{user_message[:60]}'! "
            "Let's break it down step-by-step on the board and add it to your Smart Notepad. "
            "Did you understand this part, or should I explain with a simpler example?\n"
            "(Tip: Add your GEMINI_API_KEY in .env to enable full live voice & Gemini reasoning.)"
        )
