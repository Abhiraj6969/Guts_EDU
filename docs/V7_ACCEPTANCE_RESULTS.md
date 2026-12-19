## V7 Studio | Iteration 26 | 15 December 2026

Studio is an opt-in preview. Launch GUTS Studio.cmd from the project root. GUTS EDU.exe still opens V6.5 by default. 238 tests passed. Seven offscreen lessons reached teaching. A separate Windows physics session restored the first unfinished slide, notes, selected point, attempts and question after restart. See [acceptance results](V7_ACCEPTANCE_RESULTS.md).

[Dashboard](test-runs/v7-final/form.png) | [Live generation](test-runs/v7-final/generation.png) | [Notebook](test-runs/v7-final/notebook.png) | [Teaching](test-runs/v7-final/teaching.png) | [Restored](test-runs/v7-final/restored.png) | [Tests](test-runs/v7-final-tests.xml)

The Windows two-process replay prepared four physics slides in 16.195 s. The Studio flag activated production controls with temporary storage. The first dashboard test exposed overlapping buttons. Fixed the editor height and retested. A missing QML path selected the static fallback. Graphics driver loss was not tested. The separate launcher was inspected and the environment path exercised directly from Python. From the project root use fresh benchmark output folders.

~~~powershell
.\.venv\Scripts\python -m benchmarks.v7_ui baseline
.\.venv\Scripts\python -m benchmarks.v7_ui prototype2
.\.venv\Scripts\python -m benchmarks.studio_lesson v7-final
.\.venv\Scripts\python -m pytest -q --tb=short --junitxml=docs/test-runs/v7-final-tests.xml
$env:GUTS_STUDIO="1"
.\.venv\Scripts\python -m benchmarks.v7_ui studio
.\.venv\Scripts\python -m benchmarks.syllabus_desktop docs/test-runs/v7-subjects VM VP VA VC VE VF VU
~~~

The short desktop samples cannot establish sustained FPS or GPU budgets. A Cinematic transition coincided with a 179 ms event-loop gap. The GPU counter sample is sparse. Voice output was device-muted and no physical microphone or human listening test ran. The latest unfinished Studio lesson replaces the previous resume slot. Crash recovery during generation, complete math layout, general subject accuracy, long-session performance, true 3D educational models, free-form Hinglish reliability and an independent installer remain open. V6.5 limitations still apply.

Repeat the Studio dashboard mode transition with timestamped per-process GPU engines, Qt rendering callbacks and event-loop samples for 60 seconds per mode, both idle and during local inference. Isolate the 179 ms gap and compare lazy versus preloaded Crystal initialization before changing defaults. Then test seven-subject teaching in Studio with selected-object questions and physically authorized audio.
