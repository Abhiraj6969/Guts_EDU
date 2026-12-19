# GUTS EDU · Consolidation and acceptance review

14 December 2026. Beta acceptance remains open. Iteration numbers in the owner's brief describe work areas. Results below cover a bounded integration cycle with partial progress in those areas.

## Starting point

The original iteration 20 ZIP contained 292 members. CRC, hashes of the individual files against the workspace and SHA-256 of the ZIP were checked before edits. The ZIP digest was d832c0e7a2f2db224212703ae77a7ebced378d181188b1c3b7c6419ce6dd8c02. The folder lacks Git metadata. The original Guts_AI tree was left unchanged.

## Production entry and recovery

[Initial session](test-runs/i21-entry.jsonl) · [Comparison replay](test-runs/i21-recheck.jsonl)

Both runs invoked main.main in a fresh process, used real Qt controls offscreen with temporary storage, and restarted in another process. Only synthetic microphone frames and a silent sink were used. A deliberately absent model name and temporary fallback mapping exercised the real local transport without changing installed models. The app recovered, answered a new question about evaporation, prepared an AI roadmap and notebook, announced readiness, started narrating, paused for a question, resumed, switched to Python, restored an edit at the original line and recovered the local report after restart. This short exercise ended early by design. It does not demonstrate cross-process restoration of unsaved edits.

The initial comparison used a dog image and a weather forecast to contrast labels and predictions. After requiring a shared example, the answer used cat and dog for the very same image. A queued narration task previously spoke after pause. The automatic start now checks the lesson turn before narration. The replay did not repeat that stale line.

The original live_voice_36 architecture uses native bidirectional audio, provider transcripts and reconnection. EDU does local phrase recognition, explicit task routing and local notebook work. Typed local actions and completed Live transcripts share the controller. Existing SDK configuration and simulated transport tests cover only part of the lifecycle. No credentials were imported. A real remote session, seamless provider handoff and external usage limits remain untested.

## Multilingual diagnosis

[Original and regenerated audio probes](test-runs/i21-probe/results.jsonl) · [Hindi decoder variants](test-runs/i21-probe/hindi-retry.jsonl) · [Paired benchmark](test-runs/i21-language/summary.json) · [Raw rows](test-runs/i21-language/rows.jsonl)

The saved Hindi reference routed to Artificial Intelligence as text. Whisper base detected Hindi at 0.804 confidence, then produced Urdu script. The generic Hindi prompt omitted the acronym. Small-model candidates produced a single ambiguous syllable. No automatic AI lesson should be inferred. The synthetic WAV was 22,050 Hz before resampling. The first file-path probe hit an installed PyAV metadata argument mismatch. The retry used the production PCM conversion. The initial empty trace is preserved.

The iteration 20 economics audio was never saved. The same text was synthesized again and that new waveform was saved. Its detector chose English at 0.874 confidence. The first pass returned a singular stem and distorted the learning verb. A Roman-script prompt recovered economics. Additional renders varied in spelling and pronunciation. The retry uses subject evidence, a narrow phonetic check for long subject words, academic spelling normalization and negative-request checks. A failure to understand prompts a retry in the selected language. The many synthetic variants do not establish human recognition.

### First paired run

The manifest was frozen before decoding. Development uses 120 requests and the reserved group uses 30 further requests with separate topic names and phrasing. Both use the same synthetic voices. This benchmark scores the local parser and transcript, not the quality of a generated reply. A control must select the right action and matching argument. For general definitions and corrections, the comparison conservatively requires a normal chat route and matching normalized text. This can undercount paraphrases. A script match is only a character-set check. Clarifications are never counted as correct.

| Group | Typed match | Spoken match | Spoken keywords | Script | Clarified or empty | Wrong tool or argument |
|---|---:|---:|---:|---:|---:|---:|
| English development | 30/30 | 25/30 | 15/15 | 30/30 | 0 | 3 |
| Hindi development | 22/30 | 0/30 | 0/15 | 1/30 | 17 | 0 |
| Hinglish development | 55/60 | 2/60 | 23/30 | 56/60 | 4 | 2 |
| English reserved | 10/10 | 8/10 | 5/5 | 10/10 | 0 | 1 |
| Hindi reserved | 10/10 | 0/10 | 0/5 | 0/10 | 6 | 1 |
| Hinglish reserved | 10/10 | 1/10 | 4/5 | 10/10 | 0 | 0 |

A wrong general-chat routing or garbled utterance can fail the match without triggering a wrong tool. Roman Hinglish was synthesized by the installed English voice, so mispronunciation and recognizer errors are confounded. Some synthetic control prefixes are repetitive. The batch stores hashes, not the full 150 WAVs. The reserved results are pre-fix observations. After this run, development errors led to fixes for politeness prefixes and spoken arithmetic. Use fresh reserved phrases for future acceptance.

## Broader teaching and speed

[Baseline topic trials](test-runs/i21-broad.jsonl) · [Structured solution trials](test-runs/i21-broad2.jsonl)

Ten subjects included AI, Python functions, Java, networking, databases, calculus, linear algebra, motion, economics and operating systems. These local provider trials used a new two-turn exchange for each successful lesson. A first partial contains at least five words. It is not a human judgment or a desktop paint measurement. Speech preparation measures synthesis to a WAV, not acoustic output.

| Measurement | Initial | With explicit solution fields |
|---|---:|---:|
| Modules assembled | 10/10 | 9/10 |
| Generated modules, excluding reviewed AI | 9 | 8 |
| Generated assembly median | 7.53 s | 9.13 s |
| Slowest successful module | 9.33 s | 10.30 s |
| Follow-up turns | 20 | 18 |
| First partial median | 0.168 s | 0.211 s |
| Complete reply median | 1.71 s | 1.52 s |
| Slowest reply | 2.90 s | 5.53 s |
| First prepared clip median | 0.60 s | 0.50 s |
| Slowest prepared clip | 1.40 s | 4.81 s |

All observed outlines arrived within 1.4 seconds. The older 0.456-second warm completion was for a repeated prompt. It does not represent sustained performance across topics. The new schema requires solution steps and an outcome. A Python functions draft failed the second run. A failed module skips both follow-ups and is not included in the successful timing medians.

The first run treated prompts and incomplete code as worked solutions. Programming and database answers contained factual errors. Hints alone did not reliably correct them. Narrow checks now hold covered answers until inspection and can replace conflicting claims with a reviewed principle. This adds latency for those turns. Distance without direction supports average speed, so the module validator now distinguishes it from average velocity and checks simple distance-over-time results. These checks do not prove broad correctness. Local API retrieval and indexing now share admission with generation. Voice workers report activity to the same manager. The entire application has not been converted into one supervisor graph.

## Evidence limits

Physical voice, natural echo cancellation, visible layout, independent education labels and actual Gemini Live remain unverified. [Owner workflow](BETA_DEVICE_CHECK.md) describes local voluntary checks. The application exercised loopback inference with local models and local reporting. No external delivery was requested. There was no network-isolation audit.

## Completed ten-minute classroom

[Notebook](test-runs/i21-consolidated/notebook.txt) / [Conversation](test-runs/i21-consolidated/conversation.txt) / [Events](test-runs/i21-consolidated/events.jsonl) / [Report](test-runs/i21-consolidated/session-report.txt) / [Restart](test-runs/i21-consolidated/restart.json)

The synthetic beginner studied neural networks for 600 active seconds. The run closed at 607.55 seconds with seven fully narrated lines, 42 rendered clips and 201.6 seconds of simulated playback. The notebook covered inputs, weights, bias, weighted sums, training, testing and generalization. The local report recorded two correct weight answers, one ambiguous training response, one off-topic input response and one incorrect bias response. Separate practice scored 1/2. These observations describe the scripted student. They cannot measure model accuracy or learning gains. After restart all three 1024-dimensional vectors were finite, both searches retrieved page two first and the outbox was empty.

| Student question | First visible phrase (5+ words) | Complete text | Prepared audio |
|---|---:|---:|---:|
| Why training is needed | 4.10 s | 4.65 s | 5.03 s |
| Noisy labels | 1.22 s | 1.84 s | 2.24 s |
| Training vs test examples | direct | 0.016 s | 0.39 s |
| Memorization misconception | direct | 0.016 s | 0.41 s |

The first generation spent 3.79 seconds loading the model. The second spent 0.009 seconds loading. The answer on noisy labels blurred label errors and input errors. The two direct replies used reviewed material. The arithmetic event logged a clip before its desktop timing record, so its preparation time is excluded. Offscreen text and prepared WAV timing do not include sound reaching a listener.

## Diagnostic cycle

The first three-subject local trial captured all three drafts. The second rejected two drafts. The [raw drafts](test-runs/i21-context-drafts.jsonl) revealed a flattened Python definition followed by a nested print call and an incomplete Java demonstration. The repair separates only a recognizable definition and invocation and checks the syntax tree. Invalid Java notes remain rejected. The verifier also addresses misleading java.lang import advice.

[Offline replay](test-runs/i21-offline2.jsonl) exercised the notebook checks on six saved drafts and replayed recorded answers through the teacher. Both Python drafts now pass these checks. Five of six drafts passed structural review. The replay bypasses fresh generation and full lesson assembly. Static inspection corrected two Python print annotations. A SQL follow-up previously contradicted the first correction. An example request immediately following a reviewed correction can now use a second reviewed illustration and reports its own source. The replay exercised that path once. This is limited coverage. Other free-form follow-ups still need evaluation. The first offline trace stopped early because the harness used an unsupported model name.

Development-only routing on frozen transcripts changed from 25 to 28 of 30 English and 2 to 7 of 60 Hinglish. Hindi remained 0 of 30. All 120 typed references routed as expected after prefix normalization. The changes do not establish a speech recognition gain. No reserved prompts were rerun.

## Short Hindi commands and resource contention

[Original and alternate decodes](test-runs/i21-hindi/results.jsonl) / [Bounded replay](test-runs/i21-hindi/bounded.jsonl)

Thirty development utterances were regenerated once, stored and reused for each condition. The replay checked every WAV hash. Times measure local decoding with validation, excluding synthesis.

| Mode | Correct | Devanagari present | Wrong tool or argument | Median | Maximum |
|---|---:|---:|---:|---:|---:|
| Base | 0/30 | 0 | 1 | 0.80 s | 14.72 s |
| Base with Hindi prompt | 0/30 | 27 | 1 | 0.78 s | 15.45 s |
| Small with Hindi prompt | 1/30 | 30 | 2 | 2.26 s | 2.99 s |
| Base with bounded short decoding | 0/30 | 0 | 0 | 0.63 s | 1.53 s |

A short arithmetic clip produced a long string of unrelated digits. Explicit Hindi input up to four seconds now gets one deterministic decoding temperature, a token cap and a check for excessive output. Mixed recognition and longer input keep the previous decoding budget. The first trial overlapped a test run for part of the batch. The bounded replay ran separately. These are observed workloads and the full timing change cannot be attributed to code alone. No accuracy improvement was established. The larger model is not selected by default.

During concurrent testing the PDF teaching test timed out awaiting its review reply. A complete small lesson was still queued for query admission behind indexing. Compact scoped SQLite reads now precede admission, while large or source-specific searches retain their scheduler path. A regression holds the embedding slot and verifies that the desktop tutor answers from the compact lesson and provides a second grounded example. The original timeout was not instrumented enough to attribute its entire delay. The five focused tests passed, followed by [194 full-suite passes in 13.34 seconds](test-runs/i21-verified.xml). Pytest asyncio configuration and fitz deprecation warnings remain. The Live interruption test uses a fake transport. No physical devices or external providers were tested.

## Run history

From the repository root, prefix each module line with .\.venv\Scripts\python -m. Use fresh output paths for new evidence. These are historical commands on successive code versions. The secondary Hindi retry in i21-probe and interim development transcript counts in i21-parser.json used inline Python. The captured logs include unsuccessful runs.

~~~powershell
benchmarks.consolidated docs/test-runs/i21-entry.jsonl
pytest -q --tb=short --junitxml=docs/test-runs/i21-before.xml
benchmarks.language_probe docs/test-runs/i21-probe
benchmarks.speech20 docs/test-runs/i21-replay.jsonl
benchmarks.consolidated docs/test-runs/i21-recheck.jsonl
benchmarks.speech20 docs/test-runs/i21-replay2.jsonl
benchmarks.multilingual21 docs/test-runs/i21-language
benchmarks.deterministic | Tee-Object docs/test-runs/i21-math.txt
benchmarks.v52_accuracy | Tee-Object docs/test-runs/i21-grading.json
benchmarks.beta21 docs/test-runs/i21-broad.jsonl
benchmarks.speech20 docs/test-runs/i21-replay3.jsonl
benchmarks.beta21 docs/test-runs/i21-broad2.jsonl
pytest -q --tb=short --junitxml=docs/test-runs/i21-tests.xml
benchmarks.speech20 docs/test-runs/i21-replay4.jsonl
benchmarks.first_lesson docs/test-runs/i21-consolidated
benchmarks.diagnose21 docs/test-runs/i21
pytest tests/test_beta21.py -q --tb=short
benchmarks.diagnose21 docs/test-runs/i21-context
benchmarks.hindi21 docs/test-runs/i21-hindi
benchmarks.replay21
pytest -q --tb=short --junitxml=docs/test-runs/i21-final.xml
benchmarks.hindi_replay21
pytest tests/test_followup21.py tests/test_upload_teaching.py -q --tb=short
pytest -q --tb=short --junitxml=docs/test-runs/i21-verified.xml
~~~
