# Classroom Acceptance Results

## V6 classroom checkpoint, 14 December 2026

Status is partial. The Windows EXE opened Setup offscreen with the microphone off. The 60-minute plan was exercised for 21.88 active seconds over two slides. The nine differentiation sections rendered. One acknowledgement, a doubt, a second explanation, pause, break, saved edits, local report and separate simulated expiry and extension were exercised. 200 tests passed in 30.12 s.

[Setup](test-runs/v6-audio/setup.png) / [Notebook](test-runs/v6-audio/notebook.png) / [Slides](test-runs/v6-audio/slides.png) / [Event log](test-runs/v6-audio/events.jsonl) / [Suite](test-runs/v6-suite.xml)

The first desktop run showed that a free answer incorrectly allowed substitution yielding 0/0 and ignored the teaching language. The replay uses a reviewed explanation contrasting two limits in Hinglish. This targeted result does not validate other generated answers. The first screenshots lacked fonts. Loading installed fonts before creating controls fixed the offscreen render. The initial EXE probe lacked the project root on the early import path and timed out. With the probe path fixed the EXE opened Setup and exited with code zero. No production PYTHONPATH change is needed.

The matched topic probes used synthetic English audio and a fake microphone transport. Derivation, differentiation and derivatives were identifiable in all three transcripts. The last had a trailing period. Topic normalization now trims terminal punctuation while the transcript remains visible. Latencies were 12.59, 4.03 and 4.36 s under concurrent generation. No English population estimate is warranted. The previous Hindi 0/30 and mixed transcript 7/60 development findings remain unresolved.

The V6 speech replay prepared nine pages in 2.079 s. The first ready audio chunk was prepared 1.50 s after the notebook event. Real WAV synthesis used a silent sink. The paused interval was 0.17 s and the break was 0.11 s. No graded questions or external deliveries occurred. Annotations survived a second plan load in the same process. Expiration was simulated separately. The last punctuation and generic example guards were added after this UI replay. The launcher and suite were exercised subsequently.

| Subject | Pages produced | Wall seconds | Observations before guards |
|---|---:|---:|---|
| Artificial intelligence | 5 | 0.19 | Duplicate example subsequently removed |
| Python | 4 | 0.09 | Local starter material |
| Java | 4 | 60.64 | Generated example, compilation claim needs review |
| Computer networking | 4 | 82.13 | Incorrectly described a hub as a switch |
| Physics | 5 | 101.42 | 4 metres per second squared, JSON wrapper later cleaned |
| Dendrochronology | 4 | 103.53 | Unsupported exact planting year |

[Generated samples](test-runs/v6-subjects.jsonl) / [First-page rechecks](test-runs/v6-reviewed.jsonl). These were module trials, not complete UI sessions. The recheck reconstructed first-page inputs only. It rejected the two highlighted factual problems. Slow runs overlapped other tasks. The local model residency snapshot showed 68157440 bytes in VRAM out of 1912843795 bytes, which does not establish the cause of latency.

## Commands run in the project folder

Use the virtual environment Python with -m for these module lines. Each capture uses a fresh destination. Earlier failures are kept as evidence.

~~~powershell
benchmarks.classroom_v6 docs/test-runs/v6-desktop
benchmarks.subjects_v6 docs/test-runs/v6-subjects.jsonl
benchmarks.classroom_v6 docs/test-runs/v6-replay
pytest tests/test_classroom_v6.py -q --tb=short
benchmarks.classroom_v6 docs/test-runs/v6-audio
pytest -q --tb=short --junitxml=docs/test-runs/v6-suite.xml
benchmarks.review_v6
~~~

The EXE test command is preserved in benchmarks/launcher_v6.ps1. The suite emitted fitz and pytest asyncio deprecation warnings. Git metadata was unavailable. The pre-change snapshot and recovery ZIP include project sources and documentation, excluding Python environments, credentials, personal databases and model assets. Restore into a separate folder and retain the local environment. Prior benchmark evidence stays in the workspace.

Run fresh networking and dendrochronology modules through the V6 generator with full chapter traces. Add bounded section-level repair for rejected claims, then compare factual review and time against v6-subjects.jsonl. Never announce a rejected section as ready.

## Syllabus repair, 14 December 2026

The saved 464-character Cyber Security syllabus failed before generation. The same input now opens Smart Notebook immediately and reaches 28 pages in 73.889 seconds. All 27 topics were retained. The first hour covers eight, with 19 assigned to later sessions. Across three runs, all ten offscreen desktop cases reached review, waited for teaching activation and accepted the first typed acknowledgement. 220 tests passed in 16.437 seconds. See [the repair report](SYLLABUS_REPAIR.md).

The combined run stopped sampling during D after C. A notebook was saved, but the reason for the interrupted driver is unresolved. Repeat the uninterrupted sequence with a watchdog. No remaining reproduction of the reported rejection. Ambiguous prose and OCR line breaks can split incorrectly. Automatic checks do not certify every model claim. The desktop test muted audio and exercised the first acknowledgement only. Loading a plan after restarting returns to session one. Physical voice, standby timing, the earlier 1.375 s Dendrochronology sampling gap, full LaTeX and general factual accuracy remain open.

## V6.5 | Iteration 25 | 14 December 2026

231 tests passed including the previous 220. Seven offscreen desktop subjects reached review and teaching across runs. The saved 27-topic Cyber Security replay prepared eight sections and 26 pages in 83.582 seconds with 540 observed notebook changes. Nineteen topics remain scheduled. Two typed acknowledgements and a pause/resume were exercised. See [visual acceptance](VISUAL_NOTEBOOK_ACCEPTANCE.md) and [audio evidence](VOICE_COMPARISON_RESULTS.md).

Partial acceptance. No authorized Gemini Live comparison, human ratings, physical microphone, audible interruption or sustained device run. Generated examples can contain factual errors. Free-form Hinglish can fall back to the written answer. Long labels, narrow windows, full math layout, cross-process session continuation, the earlier C to D sampler stall and full 27-topic content review remain open.

## V7 Studio | Iteration 26 | 15 December 2026

Studio is an opt-in preview. Launch GUTS Studio.cmd from the project root. GUTS EDU.exe still opens V6.5 by default. 238 tests passed. Seven offscreen lessons reached teaching. A separate Windows physics session restored the first unfinished slide, notes, selected point, attempts and question after restart. See [acceptance results](V7_ACCEPTANCE_RESULTS.md).

The short desktop samples cannot establish sustained FPS or GPU budgets. A Cinematic transition coincided with a 179 ms event-loop gap. The GPU counter sample is sparse. Voice output was device-muted and no physical microphone or human listening test ran. The latest unfinished Studio lesson replaces the previous resume slot. Crash recovery during generation, complete math layout, general subject accuracy, long-session performance, true 3D educational models, free-form Hinglish reliability and an independent installer remain open. V6.5 limitations still apply.
