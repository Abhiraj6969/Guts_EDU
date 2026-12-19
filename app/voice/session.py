"""One active speech turn per socket. A new utterance interrupts the previous turn."""

import asyncio
import json
from uuid import uuid4

from fastapi import HTTPException, WebSocketDisconnect

from app.voice.stream import speak_stream
from app.voice.local import UncertainSpeech


async def run_session(ws, user, recognizer, answer, notify, synth):
    active = None
    output = ws.query_params.get("audio") == "1"
    language = ws.query_params.get("language")
    if language not in (None, "hi", "en", "mixed"):
        await ws.close(code=1008)
        return

    async def process(audio):
        turn = str(uuid4())
        try:
            notify(user, "TRANSCRIBING")
            transcript = await asyncio.to_thread(recognizer.transcribe, audio, language)
            if not transcript:
                await ws.send_json({"turn": turn, "final": ""})
                return
            await ws.send_json({"turn": turn, "final": transcript})
            if output and ws.query_params.get("stream") == "1":
                await speak_stream(ws, synth, turn, lambda publish: answer(transcript, user, turn, publish))
                return
            result = await answer(transcript, user, turn)
            await ws.send_json(result)
            if output:
                notify(user, "SPEAKING")
                import re

                for sentence in re.split(r"(?<=[.!?\u0964])\s+", result["answer"]):
                    clip = await asyncio.to_thread(synth.wav, sentence)
                    if clip:
                        await ws.send_bytes(clip)
        except UncertainSpeech as exc:
            await ws.send_json({"turn": turn, "clarification": str(exc)})
        except (ValueError, RuntimeError, HTTPException, OSError):
            await ws.send_json({"turn": turn, "error": "Unable to complete this voice turn"})
        finally:
            notify(user, "IDLE")

    try:
        notify(user, "LISTENING")
        while True:
            message = await ws.receive()
            if message["type"] == "websocket.disconnect":
                break
            audio = message.get("bytes")
            if audio is None:
                try:
                    control = json.loads(message.get("text", ""))
                except ValueError:
                    control = None
                if control != {"type": "interrupt"}:
                    await ws.send_json({"error": "Send a final WAV utterance or an interrupt message"})
                    continue
            if active:
                if not active.done():
                    notify(user, "INTERRUPTED")
                    active.cancel()
                await asyncio.gather(active, return_exceptions=True)
            if audio is not None:
                if len(audio) > 640_100:
                    await ws.close(code=1009)
                    break
                active = asyncio.create_task(process(audio))
    except WebSocketDisconnect:
        pass
    finally:
        if active:
            active.cancel()
            await asyncio.gather(active, return_exceptions=True)
