"""Measure a full synthetic desktop voice turn, up to first synthesized PCM clip."""

import asyncio
import json
import time

from app.monitoring.hardware import hardware, utilization
from app.providers.desktop import LocalTeacher
from app.voice.local import Recognizer
from app.voice.synthesis import Synthesizer
from core.config import AppConfig


async def run():
    config = AppConfig.load()
    synth = Synthesizer(config.data_dir / "voices")
    teacher = LocalTeacher(config.local_model)
    listener = Recognizer()
    audio = synth.wav("Why does ice float on water?")
    started = time.perf_counter()
    timings = {}
    memory = []
    sentences = asyncio.Queue()

    def visible(partial):
        if partial.strip() and "first_visible_s" not in timings:
            timings["first_visible_s"] = time.perf_counter() - started

    def enqueue(sentence):
        timings.setdefault("first_sentence_s", time.perf_counter() - started)
        sentences.put_nowait(sentence)

    async def sample():
        while True:
            memory.append(await asyncio.to_thread(utilization))
            await asyncio.sleep(1)

    async def speak():
        while True:
            sentence = await sentences.get()
            if sentence is None:
                return
            clip_started = time.perf_counter()
            clip = await asyncio.to_thread(synth.wav, sentence)
            if clip and "first_audio_s" not in timings:
                timings["first_audio_s"] = time.perf_counter() - started
                timings["first_clip_synthesis_s"] = time.perf_counter() - clip_started

    monitor = asyncio.create_task(sample())
    speaker = asyncio.create_task(speak())
    try:
        transcript = await asyncio.to_thread(listener.transcribe, audio, "en")
        timings["recognition_s"] = time.perf_counter() - started
        teacher.on_partial = visible
        teacher.on_sentence = enqueue
        reply = await teacher.ask_text("Answer in two brief English sentences.", transcript)
        timings["complete_text_s"] = time.perf_counter() - started
        sentences.put_nowait(None)
        await speaker
        timings["complete_audio_s"] = time.perf_counter() - started
        print(
            json.dumps(
                {
                    "transcript": transcript,
                    "answer": reply,
                    "timings": timings,
                    "provider": teacher.provider.latency,
                    "hardware": hardware(),
                    "model": config.local_model,
                    "resource_samples": memory,
                    "peak_process_rss_mib": max((s["process_rss_mib"] for s in memory), default=None),
                    "peak_device_used_mib": max(
                        (s["gpu_used_mib"] for s in memory if s["gpu_used_mib"] is not None), default=None
                    ),
                }
            )
        )
    finally:
        monitor.cancel()
        speaker.cancel()
        await asyncio.gather(speaker, monitor, return_exceptions=True)


if __name__ == "__main__":
    asyncio.run(run())
