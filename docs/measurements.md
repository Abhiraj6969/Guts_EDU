# Target-laptop measurements

These runs used Windows on an Intel Core i5-13420H, 16,013 MiB of visible system RAM and a GeForce RTX 3050 A Laptop GPU with 4,094 MiB VRAM. No paid API was used.

## Answer accuracy and grounding

The 100-question workload contains addition, multiplication, linear equations, determinants and derivatives with independently computed expected answers. The tutor's deterministic route matched 100/100. Median end-to-end local API latency was 15.4 ms. Qwen3 1.7B alone matched the required output string on 1/100 at a median of 3.65 s. The baseline was limited to 32 output tokens and often produced explanations or truncated answers. This comparison measures exact-format performance on those exercises. It does not estimate general model accuracy.

On a three-section lab handout, the API embedded all three passages with BGE-M3. BM25 plus FAISS and reciprocal-rank fusion ranked the expected section first on 4/4 questions in English, Hindi and Hinglish. All four generated answers contained the expected measurement. These checks verify source selection and the numeric answer on that fixture. Free-form Hindi wording varied.

A local notebook run on a beaker and measuring-cylinder exercise produced five notes with comprehension checks. In a follow-up turn the model correctly recalled a 240 mL measurement and answered 120 mL when asked for half.

The direct math function averaged 0.0005 ms per cached result on the 100-question workload. This excludes API routing and UI rendering.

## Local model selection

Each row uses one cold-start question about why ice floats. Ollama unloaded the model after each run. Automatic device selection can include both CPU and GPU. Other setup and evaluation work was running during some samples.

| Model | Device selection | First token | Complete answer | Generation tokens/s |
| --- | --- | ---: | ---: | ---: |
| Qwen3 1.7B | CPU | 5.46 s | 6.78 s | 11.42 |
| Qwen3 1.7B | Automatic | 17.22 s | 27.24 s | 1.50 |
| Qwen3 4B | CPU | 16.55 s | 30.41 s | 4.33 |
| Qwen3 4B | Automatic | 6.47 s | 11.97 s | 10.90 |
| Qwen3.5 4B | CPU | 11.29 s | 18.75 s | 3.75 |
| Qwen3.5 4B | Automatic | 156.55 s | 163.96 s | 5.64 |
| Gemma 3 4B | CPU | 16.73 s | 22.58 s | 3.93 |
| Gemma 3 4B | Automatic | 36.47 s | 41.07 s | 5.43 |

Qwen3 1.7B on CPU is the default. The Qwen3 4B sample spent its response budget on reasoning-style commentary. It did not reliably deliver the requested concise answer in this test.

## Speech and interruption

Each Whisper model received the same three synthesized WAV clips in the side-by-side run. The Hindi and mixed-language clips used the Hindi language hint. Word error rate includes substitutions, deletions and insertions and can exceed 100 percent.

| CPU INT8 recognizer | English WER | Hindi WER | Hinglish WER |
| --- | ---: | ---: | ---: |
| Tiny | 0% | 100% | 150% |
| Base | 0% | 67% | 63% |
| Small | 0% | 50% | 25% |

Base remains the default for responsiveness. Small took approximately 10–14 seconds per sample during this comparison. Hindi and Hinglish speech accuracy needs further work with human speakers, different accents and actual microphones. Typed Hindi bypasses this source of error.

A full synthetic English turn used Piper input, local Whisper Base, Qwen3 1.7B and sentence-level Piper output. Recognition took 4.01 s. The language model produced its first token after another 6.83 s. The first synthesized answer clip was ready at 12.52 s after input, missing the 2–4 s target. The complete audio was ready at 14.09 s. Peak sampled Python process memory was 406 MiB, excluding the Ollama service. Peak device-wide GPU memory usage was 210 MiB.

A paced microphone-callback test with 50 ms synthetic frames observed the first audio-level notification at 66.8 ms and the interruption callback at 192.2 ms. Physical speaker stop latency and echo rejection still require an acoustic test.

## Continuous operation

The 30-minute stability run completed 63 synthetic English voice turns in 1,803.79 seconds. Each turn transcribed a WAV, requested the same local definition, checked the answer and synthesized the reply. The longest interval between completed turns was 82.48 seconds, including a planned 20-second pause. This exceeded the benchmark's 60-second limit. The run therefore missed its continuity target and stopped before its final database-count assertion.

A separate loopback WebSocket test returned a playable WAV on three consecutive requests. First audio took 16.31, 9.82 and 6.98 seconds respectively for the same definition. Each exceeded the 2–4 second target.

## Reproduction

Use the project virtual environment and run the benchmark modules from the repository root. All generated learner records in the evaluation scripts use temporary directories.

| Module | Measurement |
| --- | --- |
| `python -m benchmarks.compare 100` | Local model and tutor on the same mathematical workload |
| `python -m benchmarks.local qwen3:1.7b qwen3:4b` | Cold CPU and automatic-device inference |
| `python -m benchmarks.speech tiny base small` | WER and per-stage latency using installed speech models |
| `python -m benchmarks.voice_turn` | First synthesized clip and sampled memory |
| `python -m benchmarks.interrupt` | Paced callback timing |
| `python -m benchmarks.grounding` | Multilingual source retrieval and numeric answers |
| `python -m benchmarks.soak 30` | Repeated synthetic voice turns with SQLite persistence |

