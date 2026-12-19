"""Compare script selection on recorded public, generated lesson clips."""

import json
import wave
import numpy as np
from pathlib import Path
from faster_whisper import WhisperModel


def run():
    out = Path("docs/test-runs/notes-desktop")
    model = WhisperModel("base", device="cpu", compute_type="int8", cpu_threads=4, local_files_only=True)
    rows = []
    for k in ("hindi", "hinglish"):
        with wave.open(str(out / f"{k}.wav")) as wav:
            data = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype("float32") / 32768
            samples = np.interp(
                np.arange(0, len(data), wav.getframerate() / 16000), np.arange(len(data)), data
            ).astype("float32")
        for prompt in (None, "नमस्ते। आज का पाठ हिंदी में है।"):
            parts, _ = model.transcribe(
                samples,
                language="hi",
                task="transcribe",
                beam_size=3,
                vad_filter=True,
                condition_on_previous_text=False,
                initial_prompt=prompt,
                temperature=0,
            )
            parts = list(parts)
            row = [k, prompt, " ".join(s.text for s in parts), [s.avg_logprob for s in parts]]
            print(row)
            rows.append(row)
    (out / "script.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8")


if __name__ == "__main__":
    run()
