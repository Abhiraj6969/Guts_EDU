"""Measure callback timing with paced synthetic frames without microphone access."""

import asyncio
import json
import time
from unittest.mock import patch

import numpy as np

from audio.microphone import MicrophoneStream


async def measure():
    loop = asyncio.get_running_loop()
    mic = MicrophoneStream()
    onset = loop.create_future()
    interrupt = loop.create_future()
    level = lambda pcm, level: onset.set_result(time.perf_counter()) if level and not onset.done() else None
    mic.on_audio_chunk = level
    mic.on_interrupt = lambda: interrupt.set_result(time.perf_counter()) if not interrupt.done() else None
    block = np.full((mic.chunk_frames, 1), 0.08, dtype="float32")
    frame_seconds = mic.chunk_frames / mic.sample_rate
    with patch("audio.microphone.sd.InputStream") as stream:
        assert mic.start(loop)
        callback = stream.call_args.kwargs["callback"]
        start = time.perf_counter()
        await asyncio.sleep(frame_seconds)
        callback(block, len(block), None, None)
        onset_ms = ((await onset) - start) * 1000
        mic.suppress_capture = lambda: True
        start = time.perf_counter()
        for _ in range(3):
            await asyncio.sleep(frame_seconds)
            callback(block, len(block), None, None)
        interrupt_ms = ((await interrupt) - start) * 1000
        mic.stop()
    print(json.dumps({"first_level_ms": onset_ms, "interrupt_callback_ms": interrupt_ms}))


if __name__ == "__main__":
    asyncio.run(measure())
