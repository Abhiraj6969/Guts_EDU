# Syllabus repair | Iteration 24 | 14 December 2026

The saved 464-character Cyber Security syllabus failed before generation. The same input now opens Smart Notebook immediately and reaches 28 pages in 73.889 seconds. All 27 topics were retained. The first hour covers eight, with 19 assigned to later sessions. Across three runs, all ten offscreen desktop cases reached review, waited for teaching activation and accepted the first typed acknowledgement. 220 tests passed in 16.437 seconds.

## Reproduction and diagnosis

The dashboard loaded the saved University plan for Abhiraj, Cyber Security, Introduction to Cyber Security and Cyber Ethics, Detailed mode, 60 minutes, English notes and Hinglish teaching. The baseline and final click records have identical SHA-256 digests. There was no historical data/logs directory to diagnose from. The instrumented production run recorded zero pages and failure at 0.126 s before a provider request.

Prepare Smart Notes saved setup, opened the notebook and called assemble, generate and StudySessionConfig.outline. The old outline split on newlines and semicolons only. Any trimmed piece over 180 characters raised ValueError. The comma list became one 464-character piece. No separate total character or line count cap was responsible. PDF and plain text used the same editor and validation path. The UI prefixed an assembly exception with "Could not prepare notes." The rest of this message came directly from outline. Model failures have a separate regression test.

## Current behavior

- Keep the original editor text and save structured units alongside it. Normalize spacing, broken words, page markers, list numbers, Unicode bullets and punctuation. Track parent headings and repeated occurrences. Protect quoted groups, parenthesized lists and numeric separators. Tests include Hindi, Hinglish, OCR-like text, chapter labels and decimal measurements.
- Split long material at sentence and word boundaries with a 155-character target. Try a simpler parse once on structural failure. Unreadable input gets a specific error. Imported scans require text extraction. Retry preserves completed work in the open notebook.
- Plan on a worker thread. Budget three minutes per Overview unit or seven otherwise, plus two for beginners and three for selected complex units. Cap general batches at ten units. The existing short calculus review can show more material than fits the teaching clock. These are estimates.
- Supply topic context to the local lesson generator for interpretation, objectives and a roadmap. Topic-only plans start from the requested topic or a supported curriculum. Structured local lessons publish completed content directly. The generative path streams model output. Existing checks cover structure and selected reasoning. No independent fact check of every generated page was performed.
- Finish opens the report. Prepare next syllabus session advances to the next batch, even if the student ended early. Case I exercised that button and checked the original text and Chain rule in session two.

## Desktop acceptance

Each row passed the production Prepare Smart Notes click, immediate notebook navigation, saved settings and raw text comparison, expected labels, ready state, manual teaching start, wait on slide one and typed Yes. Supplied syllabuses also had exact unit count checks. The two topic-only cases checked the requested topic. The PDF case selected a generated text PDF through the real import handler. A through I used 15 minutes. The Qt window ran offscreen with temporary data and muted audio. Seconds include setup from the start of each case. Changes count distinct observed notebook updates, sampled about every 100 ms. Gap is the longest sampling interval in seconds. Tokens indicates observed provider streaming. A fast computed lesson may finish within one sample.

| Case | Input | Units | Later | Prepared | Pages | Seconds | Changes | Gap | Tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| A | Topic only | 1 | 0 | 1 | 4 | 10.082 | 67 | 0.123 | Yes |
| B | Economics paragraph | 3 | 1 | 2 | 8 | 22.781 | 138 | 0.131 | Yes |
| C | Comma list | 7 | 5 | 2 | 8 | 19.087 | 132 | 0.125 | Yes |
| D | Physics modules | 4 | 2 | 2 | 9 | 23.438 | 152 | 0.125 | Yes |
| E | Nested bullets | 4 | 3 | 4 | 4 | 0.218 | 1 | 0.110 | No |
| F | PDF import | 3 | 1 | 3 | 3 | 0.247 | 1 | 0.112 | No |
| G | Mixed whitespace | 3 | 1 | 3 | 3 | 0.121 | 1 | 0.111 | No |
| H | Glaciology | 1 | 0 | 1 | 4 | 11.192 | 84 | 0.122 | Yes |
| I | Large syllabus | 1004 | 1002 | 2 | 2 | 0.122 | 1 | 0.104 | No |
| J | Saved Cyber Security plan | 27 | 19 | 8 | 28 | 73.889 | 517 | 0.122 | Yes |

## Intermediate findings and evidence

The first successful saved-plan replay took 87.792 s. The first matrix exposed a PDF page marker treated as a lesson. After removing it, the next combined run revealed seven failed clicks while a cancelled explanation was still pending. The UI now opens the notebook immediately and waits for cancellation before generating. The final J to A transition exercised pending cleanup. The combined run stalled in D. In a separate run D generated a notebook but failed its exact count check. The inline module splitter detached numeric prefixes and created six units instead of four. Keeping each prefix with the module fixed this. The table uses J and A-C from the combined run, E-I from the continuation and D from the corrected replay. Individual generation times vary.

- [Baseline](test-runs/syllabus-baseline/events.jsonl), [first repair](test-runs/syllabus-reported/events.jsonl), [initial matrix](test-runs/syllabus-matrix/events.jsonl), [cancellation reproduction](test-runs/syllabus-final/events.jsonl)
- [Continuation](test-runs/syllabus-cont/events.jsonl), [corrected physics replay](test-runs/syllabus-physics/events.jsonl), [combined desktop trace](test-runs/syllabus-verified/events.jsonl), [saved-plan screenshot](test-runs/syllabus-verified/J-notebook.png), [regression XML](test-runs/syllabus-tests.xml)
- Run from the project root with the project environment and local provider. Use a fresh output folder. Case J reads the current last plan, so it depends on the saved input.

~~~powershell
.\.venv\Scripts\python -m benchmarks.syllabus_desktop docs/test-runs/replay24 J A B C D E F G H I
.\.venv\Scripts\python -m pytest -q --tb=short
~~~

## Remaining work

The combined run stopped sampling during D after C. A notebook was saved, but the reason for the interrupted driver is unresolved. Repeat the uninterrupted sequence with a watchdog. No remaining reproduction of the reported rejection. Ambiguous prose and OCR line breaks can split incorrectly. Automatic checks do not certify every model claim. The desktop test muted audio and exercised the first acknowledgement only. Loading a plan after restarting returns to session one. Physical voice, standby timing, the earlier 1.375 s Dendrochronology sampling gap, full LaTeX and general factual accuracy remain open.

Instrument the desktop replay with a watchdog and task diagnostics, then rerun C to D and the full sequence to investigate the interrupted sampler. Save and restore the next unfinished syllabus session across process restarts. First reproduce with case I after session one, reopen the isolated data directory and assert that Chain rule is next. Keep a deliberate restart option and test legacy plans without session metadata.
