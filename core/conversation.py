"""Desktop session boundary. Keep educational state and local tools across voice changes."""
import asyncio
from core.gemini_live import GeminiTeacherClient, HAS_GENAI


class Conversation:
    def __init__(self, tutor, config, schedule, microphone, factory=GeminiTeacherClient):
        self.tutor = tutor
        self.config = config
        self.schedule = schedule
        self.microphone = microphone
        self.factory = factory
        self.mode = "local"
        self.live = None
        self.revision = 0
        self.on_status = self.on_audio_chunk = self.on_text_chunk = None
        self.on_user_transcript = self.on_interrupted = None

    @property
    def available(self):
        return bool(HAS_GENAI and self.config.live_eligible and self.config.gemini_api_key)

    @property
    def is_live_connected(self):
        return self.live is not None and self.live.is_live_connected

    def capabilities(self):
        return {"local": ("text", "notes", "math", "retrieval", "speech"),
                "live": ("native_audio", "transcription") if self.available else (),
                "mode": self.mode, "connected": self.is_live_connected}

    def report(self, text):
        if self.on_status:
            self.on_status(text)

    async def text(self, profile, question, line):
        # Typed content and all retrieved material stay in the existing local pipeline.
        return await self.tutor.text(profile, question, line)

    async def start(self, mode, language, *, consent=False):
        if mode not in {"local", "auto", "live"}:
            raise ValueError("Unknown conversation mode")
        revision = self.revision + 1
        await self.stop_live()
        if self.revision != revision:
            return False
        self.mode = mode
        if mode == "local" or not (self.available and consent and self.microphone()):
            self.report("Auto · local" if mode == "auto" else "Local · offline")
            if mode == "live":
                self.mode = "local"
            return False
        try:
            client = self.factory(self.config.gemini_api_key, live_model=self.config.gemini_live_model,
                                  schedule=self.schedule)
            client.education_only = True
            self.live = client
            def forward(name):
                def receive(value=None):
                    if self.live is not client or not self.microphone():
                        return
                    if name == "on_status" and not client.is_live_connected:
                        self.detach()
                        self.report("Local · Live unavailable")
                        return
                    handler = getattr(self, name)
                    if handler:
                        handler() if value is None else handler(value)
                return receive
            for name in ("on_audio_chunk", "on_text_chunk", "on_user_transcript", "on_interrupted", "on_status"):
                setattr(client, name, forward(name))
            self.report("Live · connecting")
            client.start_live("You are a study tutor. Speak briefly in " + language +
                              ". Start with the answer. Leave lesson creation and controls to the desktop. "
                              "Never claim to have used tools, read files or saved work.")
            return True
        except Exception:
            await self.stop_live()
            self.report("Local · Live startup failed")
            return False

    async def send_audio_pcm(self, pcm):
        client = self.live
        if self.is_live_connected and self.microphone():
            try:
                async with asyncio.timeout(2):
                    await client.send_audio_pcm(pcm)
            except Exception:
                if self.live is client:
                    await self.stop_live()
                    self.report("Local · Live audio failed")

    def detach(self):
        self.revision += 1
        client, self.live = self.live, None
        self.mode = "local"
        self.report("Local · offline")
        return client

    async def stop_live(self):
        client = self.detach()
        if client:
            await client.stop_live()
