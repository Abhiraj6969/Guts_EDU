# Live Smart Notes · 14 December 2026

## Observed problem

The [original Qt click](test-runs/live-before/events.jsonl) started the notebook task. The local queue admitted the request at 0.098 s and the first token arrived at 9.296 s. At 13.34 s the dashboard was still visible and the notebook had zero characters. The event loop was able to resize the window. The observed stall came from waiting for all sections before navigation and from losing the stream between provider and notebook. This trial cannot exclude other stalls on the owner's machine.

## Desktop evidence

| Workload | Result |
|---|---|
| [Astronomy](test-runs/live-after/events.jsonl) | Screen change at 12 ms, first model token at 7.86 s, 136 observed content changes including outline and final render. Ready at 29.77 s. Longest sampling gap 193 ms. |
| [Python](test-runs/live-python/events.jsonl) | Screen change at 9 ms. The local starter populated four slides by 0.36 s. |
| [Dendrochronology](test-runs/live-unfamiliar/events.jsonl) | Screen change at 16 ms. Real model stream, 115 observed content changes, scroll position held at 7. Ready at 30.58 s. Longest sampling gap 1.375 s. |
| [Differentiation](test-runs/live-maths/events.jsonl) | Nine authored sections with local symbolic checks in 1.20 s. English notes, Hinglish teaching. Active time 23.17 s of a planned hour. One negative response, a different explanation, a limit question, one acknowledgement and slide two pause/resume. Also tested a break, saved annotations and simulated expiry. |

[Live draft](test-runs/live-unfamiliar/stream.png) / [Checked notebook](test-runs/live-unfamiliar/checked.png) / [Mathematics](test-runs/live-maths/notebook.png) / [Teaching](test-runs/live-maths/slides.png).

The desktop probes called main.main with temporary storage, real Qt controls and offscreen painting. Timings start inside the running window. The click measurements record a stack change, not monitor paint. Heartbeats targeted 100 ms. Counts include non-token updates. Python and calculus publish actual prepared sections without artificial typing. The early astronomy screenshot revealed redundant numbering, corrected in the later stream. Earlier status fields sampled the hidden setup label. The last unfamiliar-topic trace samples the visible notebook label.

The unfamiliar-topic session crossed Windows Kernel-Power 506/507 events at 21:29:11 and 21:40:47. Its 725.76 s wall-clock finish is unsuitable as a teaching benchmark. The classroom now uses Windows unbiased interrupt time. A simulated clock regression passed. Sleep and resume on the final build still require observation.

## Reliability and limits

[Injected failures](test-runs/live-final-controls.jsonl) exercised repeated clicks, an admitted delayed task, reading an earlier section, scrolling, cancellation, stale callbacks, model failure, timeout, invalid output, optional diagram failure, retry, simulated audio errors and closing while generating. The test uses a substitute provider to check state transitions. It does not establish real driver recovery. Preview text is provisional. Retry keeps completed sections in the same window. Local snapshots include the configuration and pages. Cross-process resumption is pending.

Qt renders Markdown and basic mathematical notation. Full LaTeX is pending. Processing uses the existing shared model scheduler, worker threads and qasync callbacks. Subject checks cover only a subset of factual errors. Native Live parity remains unverified. Synthetic speech was rendered to a silent sink in the mathematics trial. Other probes muted playback. The synthetic word Derivatives was misheard as Derrithatives. Physical mic, speaker, echo, pronunciation and human comprehension have not been validated. No external provider was activated. No original Guts_AI files were changed.

[Final regression suite](test-runs/live-final.xml) passed 204 tests in 22.94 s. Warnings remain for fitz and the pytest asyncio configuration. The workflow runs above predate the final awake-time and control refinements. The final control replay and suite include those changes.

## Reproduction

Use the virtual environment Python with -m and a new destination per run. The baseline command applies only to the original source snapshot with the probe added.

~~~powershell
benchmarks.live_notes docs/test-runs/live-before Astronomy --before
benchmarks.live_notes docs/test-runs/live-after Astronomy
benchmarks.classroom_v6 docs/test-runs/live-maths
benchmarks.live_notes docs/test-runs/live-python Python
benchmarks.live_failures docs/test-runs/live-failures.jsonl
benchmarks.live_failures docs/test-runs/live-close.jsonl
benchmarks.live_notes docs/test-runs/live-unfamiliar Dendrochronology
pytest -q --tb=short --junitxml=docs/test-runs/live-tests.xml
pytest tests/test_live_notes.py tests/test_focus_timer.py -q --tb=short --junitxml=docs/test-runs/live-clock.xml
benchmarks.live_failures docs/test-runs/live-final-controls.jsonl
pytest -q --tb=short --junitxml=docs/test-runs/live-final.xml
~~~

The workspace has no Git metadata. The original 248-member V6 archive matched the working files byte for byte before edits. The archives exclude private databases, credentials, models and the Python environment.
