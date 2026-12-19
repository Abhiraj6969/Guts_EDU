"""Paired offline Hindi decoder experiment on development prompts only."""
import hashlib
import io
import json
import sys
import time
import wave
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel
from app.voice.local import Recognizer, checked_transcript
from app.voice.synthesis import Synthesizer
from benchmarks.multilingual21 import check
from core.config import get_data_dir


def run(folder):
    folder.mkdir(exist_ok=False)
    rows = json.loads((folder.parent/"i21-language/manifest.json").read_text(encoding="utf8"))
    synth = Synthesizer(get_data_dir()/"voices")
    base = Recognizer()
    small = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4, local_files_only=True)
    with (folder/"results.jsonl").open("x", encoding="utf8") as log:
        for i, row in enumerate(rows):
            if row["split"] != "development" or row["language"] != "Hindi":
                continue
            clip = synth.wav(row["reference"])
            (folder/f"{i}.wav").write_bytes(clip)
            with wave.open(io.BytesIO(clip)) as wav:
                data = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype("float32")/32768
                x = np.interp(np.arange(0,len(data),wav.getframerate()/16000),np.arange(len(data)),data).astype("float32")
            for mode in ("current","prompt","small"):
                start = time.perf_counter()
                try:
                    if mode == "current":
                        text = base.transcribe(clip, "hi")
                    else:
                        model = small if mode == "small" else base.model
                        segments, _ = model.transcribe(x, language="hi", beam_size=3, vad_filter=True,
                            initial_prompt="नमस्ते। यह हिंदी में बातचीत है।", condition_on_previous_text=False)
                        text = checked_transcript(list(segments),True,len(x)/16000)
                except RuntimeError:
                    text = ""
                print(json.dumps(dict(i=i, reference=row["reference"], mode=mode, text=text,
                    seconds=time.perf_counter()-start, sha256=hashlib.sha256(clip).hexdigest(),
                    **check(row,text))),file=log,flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
