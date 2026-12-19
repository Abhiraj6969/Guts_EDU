"""Compare decoding conditions on the saved synthetic Hindi and regenerated economics clips."""
import io
import json
from pathlib import Path
import sys
import time
import wave

import numpy as np
from faster_whisper import WhisperModel
from app.cognition.study_intent import learning_goal
from app.voice.synthesis import Synthesizer
from core.config import get_data_dir


def run(path):
    path.mkdir(exist_ok=False)
    synth = Synthesizer(get_data_dir()/"voices")
    model = WhisperModel("base", device="cpu", compute_type="int8",cpu_threads=4,local_files_only=True)
    cases = ["मुझे एआई सीखना है।", "Mujhe economics basic se seekhna hai.", "मुझे गणित सीखना है।",
             "Mujhe physics nahi padhni hai.", "मुझे विज्ञान पढ़ना है।"]
    with (path/"results.jsonl").open("x") as log:
        for i, ref in enumerate(cases):
            audio = Path("docs/test-runs/phase2-asr/4.wav").read_bytes() if not i else synth.wav(ref)
            (path/f"{i}.wav").write_bytes(audio)
            with wave.open(io.BytesIO(audio)) as wav:
                rate = wav.getframerate()
                samples = np.frombuffer(wav.readframes(wav.getnframes()), "<i2").astype("float32")/32768
            data = np.interp(np.arange(0,len(samples),rate/16000),np.arange(len(samples)),samples).astype("float32")
            language, confidence, _ = model.detect_language(audio=data)
            for lang, prefix in [("en",None),("hi",None),("hi","हिंदी में पढ़ाई। मुझे सीखना है। विषय और उदाहरण।"),
                                 ("en","Mujhe padhna hai. Mujhe seekhna hai. Basic se samjhao. Hinglish mein English terms.")]:
                start = time.perf_counter()
                segments, _ = model.transcribe(data,language=lang,initial_prompt=prefix,task="transcribe",
                    beam_size=3 if prefix or lang=="hi" else 1, vad_filter=True,condition_on_previous_text=False)
                segments=list(segments)
                text=" ".join(s.text.strip() for s in segments)
                print(json.dumps(dict(i=i,ref=ref,rate=rate,duration=len(data)/16000, detected=language,
                    confidence=confidence,lang=lang,prefix=prefix,text=text,goal=str(learning_goal(text)),
                    reference_goal=str(learning_goal(ref)), logprob=[s.avg_logprob for s in segments],
                    elapsed=time.perf_counter()-start)),file=log,flush=True)


if __name__=="__main__":
    run(Path(sys.argv[1]))
