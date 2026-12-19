# Evidence by scope

| Scope | Command or evidence | Latest outcome |
|---|---|---|
| Controlled streaming and runtime recovery | `python -m pytest -q tests/test_v52_stream_transport.py` | 3 passed, including cancellation, delayed headers, stalled version and connection recovery |
| Full suite | `python -m pytest -q --junitxml=docs/test-runs/profile-final-regression.xml` | 91 passed, one fitz warning |
| Real local text | `python -m benchmarks.request_profile` | Six requests per build, generated answers and timings recorded |
| Synthetic desktop voice | `python -m benchmarks.voice_turn` | Measured ASR, model, sentence and WAV readiness, two English probes |
| Classroom, educational accuracy and Hinglish | [Previous evidence](test-runs/2026-12-12-model-report.md) | 600 active seconds, 107/110 fixture labels, 7/30 Hinglish keyword hits per recognizer |

Tests use the project's virtual environment. Device capture, independent human review, production provider failover and fully isolated cold/warm comparisons remain pending.
