"""Verify real loopback HTTP and WebSocket entry points with an isolated student."""

import asyncio
import json
import os
import secrets
import socket
import tempfile
import time
from pathlib import Path

import httpx
import uvicorn
from websockets.asyncio.client import connect

from app import main as api
from app.voice.synthesis import Synthesizer


async def exercise():
    token = secrets.token_urlsafe(32)
    os.environ["GUTS_API_ACCOUNTS"] = json.dumps({"demo": token})
    speech = Synthesizer(api.config.data_dir / "voices")
    audio = await asyncio.to_thread(speech.wav, "What is density?")
    with tempfile.TemporaryDirectory() as directory, socket.socket() as sock:
        api.config.data_dir = Path(directory)
        sock.bind(("127.0.0.1", 0))
        sock.listen(16)
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(api.app, log_level="error", ws_max_size=650000))
        task = asyncio.create_task(server.serve(sockets=[sock]))
        try:
            async with asyncio.timeout(20):
                while not server.started:
                    if task.done():
                        await task
                        raise RuntimeError("API startup failed")
                    await asyncio.sleep(0.05)
            headers = {"Authorization": "Bearer " + token}
            async with httpx.AsyncClient(
                base_url=f"http://127.0.0.1:{port}", headers=headers, trust_env=False
            ) as client:
                ready = (await client.get("/ready")).json()
                api_schema = (await client.get("/openapi.json")).json()
                for route in ("/api/v1/documents", "/api/v1/quiz/submit", "/api/v1/chat"):
                    assert route in api_schema["paths"]
                assert (await client.get("/api/v1/memory", headers={"Authorization": ""})).status_code == 401
                async with connect(
                    f"ws://127.0.0.1:{port}/ws/voice?language=en&audio=1", additional_headers=headers
                ) as ws:
                    for sample in range(3):
                        start = time.perf_counter()
                        await ws.send(audio)
                        final = json.loads(await asyncio.wait_for(ws.recv(), 45))
                        result = json.loads(await asyncio.wait_for(ws.recv(), 45))
                        spoken = await asyncio.wait_for(ws.recv(), 45)
                        assert isinstance(spoken, bytes) and spoken.startswith(b"RIFF")
                        assert "mass" in result["answer"].lower()
                        print(
                            json.dumps(
                                {
                                    "sample": sample + 1,
                                    "ready": ready,
                                    "transcript": final["final"],
                                    "answer": result["answer"],
                                    "first_wav_s": time.perf_counter() - start,
                                    "wav_bytes": len(spoken),
                                }
                            ),
                            flush=True,
                        )
        finally:
            server.should_exit = True
            await asyncio.wait_for(task, 20)


if __name__ == "__main__":
    asyncio.run(exercise())
