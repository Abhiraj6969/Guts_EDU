## V6.5 | Iteration 25 | 14 December 2026

231 tests passed including the previous 220. Seven offscreen desktop subjects reached review and teaching across runs. The saved 27-topic Cyber Security replay prepared eight sections and 26 pages in 83.582 seconds with 540 observed notebook changes. Nineteen topics remain scheduled. Two typed acknowledgements and a pause/resume were exercised. See [visual acceptance](VISUAL_NOTEBOOK_ACCEPTANCE.md) and [audio evidence](VOICE_COMPARISON_RESULTS.md).

| Screenshot | Seconds to ready | Pages | Sampled updates | Visuals |
|---|---:|---:|---:|---|
| [VM](test-runs/v65-subjects/VM-notebook.png) | 0.224 | 1 | 2 | process |
| [VA](test-runs/v65-subjects/VA-notebook.png) | 0.11 | 5 | 1 | process, process, process, process, process |
| [VP](test-runs/v65-subjects/VP-notebook.png) | 0.121 | 4 | 1 | process |
| [VN](test-runs/v65-subjects/VN-notebook.png) | 10.069 | 4 | 66 | process, process, process, process |
| [VF](test-runs/v65-final/VF-notebook.png) | 9.155 | 4 | 60 | motion |
| [VU](test-runs/v65-final/VU-notebook.png) | 16.234 | 4 | 93 | process |
| [VJ](test-runs/v65-check/VJ-notebook.png) | 83.582 | 26 | 540 | process, map, map, compare, map, map, process, map |

VM is differentiation (chain rule), VA artificial intelligence, VP Python, VN packet switching, VF uniform motion, VU glaciology and VJ the saved Cyber Security syllabus. Timings include form setup, with uncontrolled host load. Compare iteration 24 at 73.889 seconds. The original dashboard data had the list in the topic field. Temporary test setup restored the requested subject and title, using the exact earlier SHA-256 syllabus digest. The original data file was left intact. Earlier subject screenshots predate removal of repeated diagrams on later slides.

Production Qt ran offscreen, with the mic unused and speech muted. HTML export was written to temporary storage and checked for captions. The classroom harness simulated two No responses, a split doubt, acknowledgement, pause and resume. [Teaching screenshot](test-runs/v65-check/VJ-teaching.png) and [trace](test-runs/v65-check/events.jsonl). No physical playback or external sharing. Saved samples use public teaching phrases.

First export attempt hit a driver import error. The initial physics rendering leaked formula markers. The original classroom slide clipped a branch and rendered Hindi as boxes. The later side-by-side layout and Nirmala TTC corrected the sample. The v65-final replay exposed an English-only second explanation after resume. The final implementation includes reviewed examples for matched premises and a caption fallback. The [earlier run](test-runs/v65-final/events.jsonl) remains available. Visual inspection covered representative pages. The comparison table and topic maps need deeper content review. No universal quality score.

### Reproduction commands

Use fresh output folders. Run the before audio step only on the earlier checkpoint with the benchmark script available.

~~~powershell
.\.venv\Scripts\python -m benchmarks.voice65 before
.\.venv\Scripts\python -m benchmarks.voice65 after
.\.venv\Scripts\python -m benchmarks.syllabus_desktop docs/test-runs/v65-cyber VJ
.\.venv\Scripts\python -m benchmarks.syllabus_desktop docs/test-runs/v65-subjects VM VP VA VN VF VU
.\.venv\Scripts\python -m benchmarks.syllabus_desktop docs/test-runs/v65-replay VJ
.\.venv\Scripts\python -m benchmarks.syllabus_desktop docs/test-runs/v65-final VJ VF VU
.\.venv\Scripts\python -m benchmarks.syllabus_desktop docs/test-runs/v65-check VJ
.\.venv\Scripts\python -m pytest -q --tb=short --junitxml=docs/test-runs/v65-tests.xml
~~~

Partial acceptance. No authorized Gemini Live comparison, human ratings, physical microphone, audible interruption or sustained device run. Generated examples can contain factual errors. Free-form Hinglish can fall back to the written answer. Long labels, narrow windows, full math layout, cross-process session continuation, the earlier C to D sampler stall and full 27-topic content review remain open.
