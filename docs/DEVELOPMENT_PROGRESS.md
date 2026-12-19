# GUTS EDU development checkpoint

## Iteration 30 | 19 December 2026

[Interface report](INTERFACE_REPORT.md) covers the responsive setup, optional motion, Smart Notes, classroom and report redesign. 256 passed in 81.66 s / Standard and Studio offscreen walkthroughs passed / Packaged --check-interface exited 0 / Three matching release hashes. No failing tests. The fitz deprecation warning remains. Physical scaling, live audio and independent language verification are pending.

Check the three-step lesson workflow and report at 125% and 150% Windows display scaling with keyboard navigation and long titles. Then separate Roman Hinglish captions from the curated ML speech script and retest Hindi and Hinglish speech.

Changed files include `ui/paper.py`, `ui/classroom_v6.py`, `ui/studio.py`, `ui/study_tools.py`, `app/education/visual_notes.py`, `app/education/ml_visual.py`, `main.py`, `benchmarks/ml_quality.py`, `benchmarks/paper_preview.py`, `scripts/refresh_paper.spec`, `docs/INTERFACE_REPORT.md`, `docs/DEVELOPMENT_STATE.json`, `docs/DEVELOPMENT_PROGRESS.md`, `docs/NEXT_ACTIONS.md`, `GUTS EDU.exe`, `GUTS EDU Tutor.exe`, `dist/GUTS_EDU.exe`. Evidence is under `docs/test-runs/paper/`.

## Verified baseline

V5.1 completed a 600-active-second desktop lesson. The saved suite has 44 passing tests and the deterministic mathematics workload scored 100/100. Both conceptual judgments were faulty. Hindi and Hinglish synthetic questions lost meaning. See [baseline results](test-runs/neural-networks-10min/results.md).

## V5.2 work in progress

Source inspection found partial implementations in `app/education/verified_lessons.py`, `app/education/assessment.py`, `app/cognition/notebook.py` and `core/orchestrator.py`. They define introductory lesson templates, structured answer classification, and desktop quiz routing. Coverage currently spans five English topic templates. The workspace has no Git metadata, so no commit or complete Git diff is available.

## Verified in this checkpoint

- The reviewed English lessons cover neural networks, fractions, DNS, loops and density. They share question metadata and expected concepts across notes and quizzes. The neural-networks lesson includes bias, the worked example and separate training, validation and testing steps. Advanced or document-specific titles still use the existing notebook generator.
- The desktop stores original answers, evidence, classifications and skill IDs. The report separates lesson observations from other practice and computes estimates only for eligible observations of the same skill. Both of Sam's misgraded answers have regression tests. Explicit arithmetic practice remains available.
- A fake clock verifies active, paused, break and closing accounting across delayed callbacks. Short breaks display seconds. One- and two-sentence constraints are applied on desktop and API text paths. Delivery cancellation now closes the streaming generator in its owning task. The Ollama reader drains normal responses through HTTP EOF.
- An intermediate full regression run passed **64 tests** including the previous 44. See the dated checkpoint below for the latest status. PyMuPDF emitted a deprecation warning. [Test result](test-runs/v52-regression.xml)
- **91/110 correct classifications (82.7%)**, **0/76 false acceptances**, **12/34 correct answers without full credit**, and zero nonliteral evidence spans. The manually labeled fixture includes the five subjects and is visible to developers. This misses the 95% goal and does not establish independent classroom accuracy. [All mistakes](test-runs/v52-accuracy.json)
- Configured footprint measured 7.96 GB with 14.50 GB of additional existing model caches. No model downloads or deletions. [Storage measurements](test-runs/v52-footprint.json)

## Partial work, errors and pending tests

- The rubric matcher conservatively abstains on unfamiliar paraphrases. No calibrated entailment model or independently adjudicated held-out set yet. The other four reviewed subjects currently have one objective each. Free-form lessons and most non-English notebooks still take the legacy generation path. Reviewed Hinglish neural-network notes and quizzes are now available. General diagram validation and full citation evaluation remain open.
- Hinglish is the requested speech priority. Both multilingual models run locally on CPU INT8. Added optional lesson vocabulary, confidence-based clarification, and a regression for the earlier prompt echo. Base abstained on the original Hinglish probe; Small transcribed the utterance but missed the technical term. Physical-mic evidence requires a voluntary recording and intended transcript. [Paired probes](test-runs/v52-speech-checkpoint.jsonl)
- V5.1 stream warnings remain an open verification item on real cancellation, timeouts and shutdown with Qt. The timer now records transitions from study start through report preparation. App initialization and post-report shutdown still require instrumentation. The historical 192.5-second discrepancy cannot be retrospectively attributed from the old log.
- The classroom rerun and 100-request component latency workload finished; see below. Remaining work includes controlled idle versus competing-work latency trials, matched 1.7B vs 4B evaluation, validated sticky failover, general task scheduling, representative human speech, independent educational review and additional subject sessions. Premium UI remains deferred.

## Exact source and evidence files

V5.2 files present on entry and carried forward: `app/education/assessment.py`, `app/education/verified_lessons.py`, `app/cognition/notebook.py`, `core/orchestrator.py`. The notebook entry-point edit predates this continuation.

Edited or added during this continuation:

- `app/education/assessment.py`, `app/education/verified_lessons.py`, `core/orchestrator.py`, `core/ai_manager.py`, `app/main.py`, `app/core/concise.py`
- `app/providers/local.py`, `app/providers/desktop.py`, `app/voice/local.py`, `app/voice/session.py`, `app/voice/stream.py`
- `focus/timer.py`, `focus/session_reporter.py`, `tests/test_v52_checkpoint.py`, `benchmarks/first_lesson.py`
- `benchmarks/data/assessment_v52.tsv`, `benchmarks/v52_accuracy.py`, `benchmarks/v52_speech_checkpoint.py`, `benchmarks/v52_multilingual.py`
- `docs/DEVELOPMENT_PROGRESS.md`, `docs/test-runs/v52-regression.xml`, `docs/test-runs/v52-accuracy.json`, `docs/test-runs/v52-footprint.json`, `docs/test-runs/v52-speech-checkpoint.jsonl`, `docs/test-runs/v52-multilingual.jsonl`

## Resume

Use the saved failures to design a second, unseen paraphrase/contradiction set with a separate reviewer. Test conservative semantic matching against that set before enabling any additional mastery updates. For quick verification run `.venv\Scripts\python -m pytest -q tests/test_v52_checkpoint.py`. The broader test and benchmark results above can be reused.

## 2026-12-09 verified continuation

This entry supersedes the interim counts above. Git status again reported no repository in this directory or its parents. No commits were made.

**Completed and measured**

- Recovered the closing event from the earlier synthetic classroom run. The app logged 600 active seconds, 607.73 elapsed seconds, seven narrated lines, five lesson judgments and zero external submissions. The report separated arithmetic practice. Lexical search found page 1. The run recorded zero dense vectors. [Session report](test-runs/v52-classroom/session-report.txt) · [Events](test-runs/v52-classroom/events.jsonl)
- The earlier semantic matching changes scored 107/110 (97.3%) on the developer-visible fixture, up from 91/110. There were zero false full-credit decisions and one correct answer without full credit. This is a development result; an independently labeled holdout remains pending. [Results and three errors](test-runs/v52-accuracy-after-frames.json)
- Recovered all 100 latency rows. Generated turns (20) measured 8.36 s p95 to first visible text and 9.44 s p95 to first audio, both above target. The benchmark labels the client request dispatch as model start. It measures component boundaries and synthetic audio under load; physical playback, isolated cold-start and clean idle comparisons remain pending. [Latency summary](test-runs/v52-latency.summary.json)
- Fixed muted playback awarding narration completion or advancing through a notebook. Muting during teaching interrupts the turn and leaves its current line available for replay. A desktop regression checks starting muted, interrupting midway, discarding the stale callback and resuming. Full suite at this point: 86 passed, one PyMuPDF deprecation warning. This also verifies the previously failing provider retry test. [Full suite](test-runs/v52-regression.xml)
- Desktop background embedding now checks the shared local runtime before its first nonempty batch. This covers a path where deterministic notes skip model startup. Embedding failure leaves text search available. Completed vectors are reused. Historical timing does not establish the exact cause of the zero-vector run.

**Partially implemented and pending**

- The interrupted multilingual benchmark had 114/180 saved outputs. Added a resume option that verifies case identities and references, skips completed cases, and writes a separate shard. Keep the two shards together. The resumed run includes the later punctuation-only rejection rule; use the paired three-question probe for a same-build model comparison.
- Rubric-based feedback, English templates and a Hinglish neural-network template work for covered objectives. Independent educational review, cross-language semantic assessment, broad diagram/citation validation, human-recorded Hinglish and split-condition latency testing remain open. Sticky multi-provider failover and matched Qwen 1.7B/4B evaluation are incomplete. Premium UI remains deferred.
- Additional DNS, density and Hinglish desktop quiz/report tests and owner-task stream cancellation tests passed in the 86-test suite. Full acoustic testing and Qt stream cleanup across every shutdown case remain pending.

**Exact files changed this continuation**

- `audio/tts.py`, `core/orchestrator.py`, `tests/test_upload_teaching.py`, `app/retrieval/desktop.py`, `tests/test_passage_search.py`, `benchmarks/v52_multilingual.py`, `docs/DEVELOPMENT_PROGRESS.md`
- `docs/test-runs/v52-regression.xml`, `docs/test-runs/v52-indexing-regression.xml`, `docs/test-runs/v52-multilingual-resumed.jsonl`

Previously landed files missing from the interim inventory: `app/education/semantic_frames.py`, `app/education/hinglish.py`, `app/cognition/notebook.py` (Hinglish route), `app/resilience/remote.py`, `requirements.txt`, `benchmarks/v52_latency.py`, `tests/test_v52_paraphrases.py`, `tests/test_v52_stream_transport.py`, `docs/test-runs/v52-accuracy-after-frames.json`, `docs/test-runs/v52-latency.jsonl`, `docs/test-runs/v52-latency.summary.json`, and the classroom evidence in `docs/test-runs/v52-classroom/events.jsonl`, `conversation.txt`, `notebook.txt` and `session-report.txt` in that directory.

**Final verification for this continuation**

- The resumed speech process completed 66 previously missing cases. Validation found all 180 unique model/language/intent/variant combinations. Each model saw the same 30 English, 30 Hindi and 30 Hinglish synthesized utterances. For Hinglish, Base and Small both retained the target keyword on 7/30. Base requested clarification 15 times and had 98.6% mean per-utterance WER; Small requested clarification once and had 71.1% WER. Median recognition was 3.72 s and 4.11 s respectively. Keyword hits are a proxy and can miss valid transliterations. No independent intent grading or physical microphone recordings. Retained Base as the default. [Combined summary](test-runs/v52-multilingual-summary.json)
- A real one-passage local embedding smoke initially returned zero vectors. A subsequent probe found the Ollama embedding endpoint healthy. A repeat saved one vector and returned the page reference. Added one bounded retry for transient transport/selected service errors, with re-admission through the priority queue. Mocked recovery, persistence, lexical fallback and repeat indexing pass. A full classroom rerun with this change is pending.
- Added typed, bounded session routing for explicitly supplied answer providers. The local resilience simulator exercises it through its existing HTTP entry point. Tests cover retaining the last healthy provider across turns, shared context, cancellation, permission failures and the two-route attempt bound. External services remain disabled by default. Production adapters and deployments need further work.
- Eight relevant tests passed after the final indexing and routing edits. The 86-test full suite ran before those final edits. [Targeted results](test-runs/v52-indexing-regression.xml)
- Additional exact files for the last steps: `app/resilience/session_route.py`, `app/resilience/demo.py`, `tests/unit/test_session_route.py` and `docs/test-runs/v52-multilingual-summary.json`. No Git repository was initialized.

**Next implementation task:** evaluate Hinglish clarification on uncertain technical terms using independent reference transcripts and transliteration-aware intent labels. Preserve the recorded 180 results as the baseline. Validate the change with newly held-out utterances, including spoken commands, before choosing a model or changing the default. In parallel with awaiting voluntary human audio, the next fully local performance task is the matched Qwen 1.7B/4B idle comparison.


## 12 December 2026 model verification

- Completed the full regression after the final indexing and routing edits. All 89 tests passed in 99.13 s. One fitz deprecation warning remains. Verified math scored 100/100 and rubric grading matched 107/110 fixture labels.
- The live Qwen3 1.7B benchmark initially stopped on an HTTP read timeout while regression testing was active. A separate retry completed. Greetings and interrupts met their targets. First visible text missed the 2 s target for both explanations and desktop casual chat. One correctly recognized English voice question took 12.79 s to first synthesized audio, exceeding the 3 s target.
- Pending tests include a repeatable idle versus competing-work latency comparison, human-recorded Hinglish, independent grading, and an end-to-end classroom repeat after indexing recovery. Next local performance task is the previously planned matched Qwen 1.7B/4B comparison with identical prompts and separately recorded startup, warm and timeout results.
- Exact files changed for this verification were this checkpoint and the following files under `docs/test-runs/`: `2026-12-12-model-report.md`, `2026-12-12-regression.xml`, `2026-12-12-accuracy.json`, `2026-12-12-math.txt`, `2026-12-12-latency.txt`, `2026-12-12-latency-retry.txt`, and `2026-12-12-voice.json`. Application source was untouched. [Detailed test report](test-runs/2026-12-12-model-report.md)

## 12 December 2026 ? Dispatch, voice profiling and timeout recovery

91 tests passed in 17.07 s. The model now receives ordinary chat immediately. Connection setup failure triggers bounded runtime recovery. A deliberately stalled version probe and delayed chat headers have separate regression coverage. Live desktop casual chat median fell from 6.04 s to 4.07 s across five prompts and still exceeds the 2 s goal. In the instrumented English voice turn, recognition took 2.44 s, model loading 4.37 s, and first audio arrived at 8.96 s. Physical speech, independent grading and full-session vector recovery are pending. Compare model residency and paging before changing the memory policy.

[Exact changed files and resume state](DEVELOPMENT_STATE.json) ? [Results and limitations](OPTIMIZATION_LOG.md) ? [38-requirement matrix](VISION_REQUIREMENTS.md)

## 13 December 2026 ? Resumed checkpoint

107 regression tests passed. The desktop now streams constrained previews. Three PDF vectors survived a fresh-process lookup. The timed run ended at 569.39 s before report closure. The next task is to repeat the full session with the verified three-page probe and inspect close, outbox and restart evidence. Two extreme lease trial samples remain under investigation. [Detailed comparison](OPTIMIZATION_LOG.md) ? [Exact files and resume state](DEVELOPMENT_STATE.json)

## 13 December 2026 ? Iteration 8

The isolated offscreen classroom completed 600 active seconds and narrated seven sections. Three vectors survived a new process. Page 2 ranked first in both searches and the conflicting document was excluded. This run used the pre-deadline application. [Student report](test-runs/dec13-full/session-report.txt) ? [Restart check](test-runs/dec13-full/restart.json)

## 13 December 2026 ? Iteration 9

116 tests passed in 16.08 s. Local generation now bounds stalled requests and cooldowns limit repeated failed replacement. The complex API path schedules retrieval and math before verification. The 100-request component run and nine device trials completed. The model defaults remain CPU and zero extra grace. Training/test prompts now distinguish unseen examples from unseen classes, and explicit short corrections receive a two-sentence cap. These last teaching changes require fresh classroom quality checks. [Measurements](OPTIMIZATION_LOG.md) ? [Checkpoint](DEVELOPMENT_STATE.json)

## 13 December 2026, iterations 10 through 12

- 10. Added authenticated document_only lookup with optional document and follow_up_to. Initial 39 requests failed on the controller transition into verification. Retained i10-lookup.jsonl. After repair, 30 PDF questions and four extra answers (Markdown, text, follow-up, multiple pages) passed exact passage and citation checks. Median 15.214 ms, p95 21.891 ms across 34 answers. Five separate controls passed with median 15.073 ms and p95 16.792 ms. Original multilingual API checks matched section and number 4/4.
- 11. Revised neural-network concepts and Hinglish explanations. Prompt guidance alone reproduced a mistaken suggestion that bias replaces missing values. The five generated turns took 10.24 to 28.79 seconds.
- 12. Added active skill context, held-out class checks, calculated examples and scoped English corrections. Reviewed five reply texts. Four used reviewed content, one generated the feature versus label distinction in 7.94 then 11.19 seconds. Short answers now retain the correction. The final replay precedes a wording refinement identifying the offset as trainable. Final pytest passed 119/119 in 25.53 s after that edit. Math passed 100/100 and development grading 110/110 with zero false accepts.
- Partial work includes literal English matching and short lesson references. Generated grounding latency, full desktop supervision, registry fallback, sustained GPU stability, voice and longer cross-language conversations remain open. Physical Hinglish and independent grading need human evidence. Current warnings concern fitz and pytest-asyncio defaults.
- [Raw timing summary](test-runs/i10-summary.json) and [regression](test-runs/i12-checkpoint.xml). Reproduce with python -m benchmarks.timed_grounding NEW.jsonl and python -m benchmarks.lesson_followups NEW_LESSON.jsonl using fresh output paths.

Next action. Add a multi-turn neural-network replay to benchmarks/lesson_followups.py covering Why, Explain this, language changes, source requests and topic switches. Capture the previous answer and cited page, test for stale context and fix the first reproduced failure.

### Files changed or created

- app/core/controller.py
- app/education/hinglish.py
- app/education/lesson_context.py
- app/education/verified_lessons.py
- app/main.py
- app/retrieval/evidence.py
- benchmarks/lesson_followups.py
- benchmarks/timed_grounding.py
- core/ai_manager.py
- core/orchestrator.py
- docs/BENCHMARK_HISTORY.jsonl
- docs/CURRENT_BASELINE.json
- docs/DEVELOPMENT_PROGRESS.md
- docs/DEVELOPMENT_STATE.json
- docs/KNOWN_ISSUES.md
- docs/NEXT_ACTIONS.md
- docs/OPTIMIZATION_LOG.md
- docs/VISION_REQUIREMENTS.md
- docs/test-runs/i10-lookup-retry.jsonl
- docs/test-runs/i10-lookup.jsonl
- docs/test-runs/i10-original.jsonl
- docs/test-runs/i10-start.zip
- docs/test-runs/i10-summary.json
- docs/test-runs/i11-live.jsonl
- docs/test-runs/i11-targeted.xml
- docs/test-runs/i12-checkpoint.xml
- docs/test-runs/i12-final.jsonl
- docs/test-runs/i12-final.xml
- docs/test-runs/i12-followups.jsonl
- docs/test-runs/i12-grading.json
- docs/test-runs/i12-math.txt
- docs/test-runs/i12-regression.xml
- tests/integration/test_local_api.py
- tests/test_lesson_context.py

## Iteration 13, 13 December 2026

Added session-local topic and example state, page lookup, language preferences and scoped assessment feedback. Replayed 22 consecutive turns twice with a temporary student and real local teacher.
The four-turn default baseline began with an unavailable-model fallback. The first extended replay repeated a paragraph for the second number, copied Hindi into Hinglish and misrepresented bias as fixed. The retry calculated named quantities, preserved weight 3 across languages and returned reviewed definitions on comparison. Page 2 is marked related because the numbers differ. Two intermediate tests failed on changed example values and stale mock expectations, then five passed. Raw partial timing can include greetings. Automatic placement requested, actual residency uncontrolled. No independent scoring.

Generated networking replies still ignore Hinglish on some turns. Short references and topic changes use limited patterns. The replay measures manager calls without physical playback. Human grading and microphone checks remain blocked.

python -m pytest tests/test_dialogue.py tests/test_lesson_context.py -q --tb=short (5 passed)
python -m benchmarks.lesson_followups docs/test-runs/i13-before.jsonl 4
GUTS_CPU_ONLY=0 GUTS_OUTPUT=144 GUTS_RESIDENT_GRACE_SECONDS=30 for python -m benchmarks.lesson_followups docs/test-runs/i13-live.jsonl 22 and i13-retry.jsonl 22

Next action. Extend shared capability routing for compound requests and measure dispatch on varied scenarios. Retest session and source boundaries.

Changed files

- app/cognition/dialogue.py
- app/education/worked.py
- benchmarks/lesson_followups.py
- core/ai_manager.py
- core/orchestrator.py
- docs/BENCHMARK_HISTORY.jsonl
- docs/CURRENT_BASELINE.json
- docs/DEVELOPMENT_PROGRESS.md
- docs/DEVELOPMENT_STATE.json
- docs/KNOWN_ISSUES.md
- docs/NEXT_ACTIONS.md
- docs/OPTIMIZATION_LOG.md
- docs/VISION_REQUIREMENTS.md
- docs/test-runs/i13-before.jsonl
- docs/test-runs/i13-live.jsonl
- docs/test-runs/i13-recovery.zip
- docs/test-runs/i13-retry.jsonl
- tests/test_dialogue.py

## Iteration 14, 13 December 2026

Extended shared fast, smart and deep dispatch and added bounded desktop context and arithmetic workers with required result validation.
17/20 to 20/20 on developer-visible dispatch cases after comparison, authoring and multiple-source misses. Additional tests cover unseen wording, density units and invalid desktop worker results. No service calls in the routing benchmark. No change to production device defaults.

Route policy remains heuristic. Per-request resource selection, full supervisor lifecycle and independent route evaluation are open. A worker timeout cannot stop already-running synchronous code.

python -m benchmarks.routing_cases docs/test-runs/i14-before.jsonl and i14-after.jsonl
python -m pytest -q tests/test_dialogue.py tests/test_lesson_context.py --tb=short (8 passed)
python -m pytest -q --tb=short --junitxml=docs/test-runs/i14-context.xml (125 passed)
python -m benchmarks.deterministic
python -m benchmarks.v52_accuracy

Next action. Index the reviewed lesson specifications across subjects and validate numerical examples. Keep unknown subjects on the general provider.

Changed files

- app/cognition/reasoning.py
- app/cognition/router.py
- app/education/lesson_context.py
- app/main.py
- benchmarks/routing_cases.py
- core/ai_manager.py
- docs/BENCHMARK_HISTORY.jsonl
- docs/CURRENT_BASELINE.json
- docs/DEVELOPMENT_PROGRESS.md
- docs/DEVELOPMENT_STATE.json
- docs/KNOWN_ISSUES.md
- docs/NEXT_ACTIONS.md
- docs/OPTIMIZATION_LOG.md
- docs/VISION_REQUIREMENTS.md
- docs/test-runs/i14-after.jsonl
- docs/test-runs/i14-before.jsonl
- docs/test-runs/i14-context-grading.json
- docs/test-runs/i14-context-math.txt
- docs/test-runs/i14-context.xml
- docs/test-runs/i14-recovery.zip
- tests/test_dialogue.py

## Iteration 15, 13 December 2026

Indexed the existing 11 concept records across five topics, with subject, internal provenance, available wording, example patterns and relations. The new scoped selector recognized seven examples. The previous neural-only selector recognized two without topic input. This measures selection only, not earlier end-to-end QA.
The first integration attempt broke short combined training and testing answers. Restored assessment priority and retained the failing XML. Verified out-of-scope dispatch with a mocked model.

No independent expert review. Internal references point to lesson definitions. Generated answers and nonindexed topics require separate validation.

Inline Python select_skill vs identify, queries in i15-before.json and topic order neural-networks, fractions, dns, loops, density, neural-networks, neural-networks
python -m pytest tests/test_knowledge.py tests/test_dialogue.py tests/test_lesson_context.py --tb=short -q --junitxml=docs/test-runs/i15-retry.xml (14 passed)

Next action. Validate formula relationships and units before returning structured examples. Exercise incorrect values and unsupported units.

Changed files

- app/education/knowledge.py
- app/education/lesson_context.py
- core/ai_manager.py
- docs/BENCHMARK_HISTORY.jsonl
- docs/CURRENT_BASELINE.json
- docs/DEVELOPMENT_PROGRESS.md
- docs/DEVELOPMENT_STATE.json
- docs/KNOWN_ISSUES.md
- docs/NEXT_ACTIONS.md
- docs/OPTIMIZATION_LOG.md
- docs/VISION_REQUIREMENTS.md
- docs/test-runs/i15-after.json
- docs/test-runs/i15-before.json
- docs/test-runs/i15-knowledge.xml
- docs/test-runs/i15-recovery.zip
- docs/test-runs/i15-retry.xml
- tests/test_knowledge.py

## Iteration 16, 13 December 2026

Added exact rational checks and unit compatibility for single equations on the shared API and desktop routes and in worked examples. Six numerical assertions previously outside calculate now yield three corrections and three confirmations. Symbolic control falls through. The initial parser misread trailing 'correct' and symbolic x as units. Both have regression coverage. Exercised 84 generated examples and three unit mutations.

Bounded English assertion syntax and supported mass, volume and density units only. No general free-text scientific correctness guarantee or independent validation.

python -m pytest -q --tb=short --junitxml=docs/test-runs/i16-verify.xml (143 passed)
Inline perf_counter timing of calculate and check_claim on seven rows in i16-claims.jsonl (timing column covers check_claim only)

Next action. Reproduce language drift with text-only Hindi and Roman Hinglish follow-ups. Preserve the current quantity and concept across switches.

Changed files

- app/cognition/router.py
- app/education/worked.py
- app/verification/quantities.py
- docs/BENCHMARK_HISTORY.jsonl
- docs/CURRENT_BASELINE.json
- docs/DEVELOPMENT_PROGRESS.md
- docs/DEVELOPMENT_STATE.json
- docs/KNOWN_ISSUES.md
- docs/NEXT_ACTIONS.md
- docs/OPTIMIZATION_LOG.md
- docs/VISION_REQUIREMENTS.md
- docs/test-runs/i16-claims.jsonl
- docs/test-runs/i16-recovery.zip
- docs/test-runs/i16-verify.xml
- tests/test_quantities.py

## Iteration 17, 13 December 2026

Added text language cues, multilingual number references and concept comparison using active lesson knowledge. The first replay drifted to cricket on the Roman Hindi ordinal. In the final replay, turns 3 through 6 consistently identified the second operand as weight 3. Language review found Roman Hinglish, Hindi, Roman Hinglish and English respectively. The last comparison used mixed Devanagari and English. No model calls on the final seven turns. These are developer observations on calculated and reviewed content.
Final suite 144 passed, previous checkpoint baseline 119 passed. Math 100/100 with median 0.372 ms versus 0.283 ms at iteration 12. Grading 110/110 development, zero false accepts. No physical microphone, model download or external delivery. The 22-turn replay at iteration 13 predates later routing edits. Automated reference tests run against final code.
Profiling lead for iteration 18. In i13-retry.jsonl the provider reported 2.535 to 2.860 seconds loading on five of six streamed turns. Prompt evaluation was 0.115 to 0.321 seconds across six. The first token is not a meaningful text measurement. Investigate residency before changing production defaults.

Free generation in Hindi and Hinglish, arbitrary translations and implicit topic switches remain unreliable. No independent language or educational scores. Hardware voice, model selection, resource policy, fallback and full supervision remain open. pytest-asyncio and fitz warnings persist.

python -m benchmarks.lesson_followups docs/test-runs/i17-before.jsonl languages (also i17-retry.jsonl) with GUTS_CPU_ONLY=0 GUTS_OUTPUT=144 GUTS_RESIDENT_GRACE_SECONDS=30
python -m pytest tests/test_dialogue.py -q --tb=short
python -m pytest -q --tb=short --junitxml=docs/test-runs/i17-final.xml
python -m benchmarks.deterministic
python -m benchmarks.v52_accuracy
python -m benchmarks.lesson_followups docs/test-runs/i17-final.jsonl languages (defaults)

Next action. Instrument benchmarks/lesson_followups.py for context, route, queue, residency, load, prompt, first meaningful segment and completion. Replay the same generated teaching prompts under matched warm and nonresident conditions. Inspect app/providers/residency.py first. Separate manager callbacks from actual UI paint.

Changed files

- app/education/text_locale.py
- benchmarks/lesson_followups.py
- core/ai_manager.py
- docs/BENCHMARK_HISTORY.jsonl
- docs/CURRENT_BASELINE.json
- docs/DEVELOPMENT_PROGRESS.md
- docs/DEVELOPMENT_STATE.json
- docs/KNOWN_ISSUES.md
- docs/NEXT_ACTIONS.md
- docs/OPTIMIZATION_LOG.md
- docs/VISION_REQUIREMENTS.md
- docs/test-runs/i17-before.jsonl
- docs/test-runs/i17-final.jsonl
- docs/test-runs/i17-final.xml
- docs/test-runs/i17-grading.json
- docs/test-runs/i17-math.txt
- docs/test-runs/i17-recovery.zip
- docs/test-runs/i17-retry.jsonl
- tests/test_dialogue.py

## 13 December 2026, iteration 18 and desktop integration

The owner redirected development from latency profiling to functional desktop repairs. The pre-integration ZIP includes the initial trace changes. The previous i17-recovery.zip is unchanged. No Git metadata was available.
 
The typed learning prompt previously missed _study_command and could reach generic chat. The exact reported verification response was not reproduced. Added bilingual learning intent, fragment handling, five-part AI notes, shared assessment concepts, notes-ready narration and one-level lesson restoration. The desktop mic now starts off, opens on request, reports callback activity and closes on disable. Voice interruption clears pending audio. The local mic diagnostic records four seconds in memory and displays its own transcript. Controls and limits are described in UI_FUNCTIONAL_TESTS.md and REAL_USER_ACCEPTANCE.md.
 
Before repairs, four 22-turn profiles each had six generated answers and two length stops. Observed CPU load median 0.0051 s warm and 1.5492 s cold. Automatic offload used 1,706,788,125 bytes in the controlled runs with load medians 0.0042 s warm and 2.2896 s cold. A requested grace does not guarantee placement. Under 3 GiB available, the old lease allows short grace only for recently successful foreground CPU Qwen 1.7B requests. Historical low memory at each previous request is unknown. Automatic placement reused a resident CPU runner on the baseline. These trials are not end-to-end quality or meaningful text benchmarks. No production lease defaults changed. Token-limit stops now add a visible warning or reject incomplete structured output. Automatic continuation and meaningful UI paint timing remain pending.
 
The first desktop harness stalled when synthetic input stopped. Later runs supplied timed silence. The fourth and fifth runs restored notebook edits after Python. Run five resumed line one after mute, credited it only when the silent sink finished and restored line two after switching topics. Earlier Python output had a compilation misconception. A bounded notebook check now handles that claim. General content quality is not independently verified.
 
Final regression 158 passed in 15.58 s, up from the prior 144. Development grading 110/110 without false accepts. Math 100/100. Warnings remain for fitz and pytest-asyncio. See repair-summary.json for timing and separate speech outcomes.

English synthetic learning intent passed. Mixed speech corrupted the goal and Hindi requested clarification. The new clarification branch was tested on text after the ASR probe. Physical mic, speaker and visible desktop acceptance, independent educational labels, real fallback, original cloud comparison, full timed rerun and deeper supervisor integration remain open.

Next action. Run the saved English and Hinglish learning requests through the desktop with a voluntary real microphone, checking audio levels and technical terms. Independently extend benchmarks/desktop_repair.py to compare mixed ASR with and without lesson vocabulary, score clarification separately and replay a full interrupted question and answer before a timed classroom.

### Commands and probes

- python -m benchmarks.lesson_followups docs/test-runs/i18-baseline.jsonl 22 observe (GUTS_OUTPUT=144 GUTS_CPU_ONLY=0 GUTS_RESIDENT_GRACE_SECONDS=30). Repeat i18-cold.jsonl 22 cold and i18-warm.jsonl 22 warm. Repeat i18-cpu-cold.jsonl 22 cold with GUTS_CPU_ONLY=1.
- python -m benchmarks.desktop_repair docs/test-runs/repair-1.jsonl (timeout). Repeat with fresh filenames repair-2 through repair-5 after fixes, GUTS_CPU_ONLY=0 for runs 4 and 5.
- python -m pytest -q --tb=short --junitxml=docs/test-runs/repair-checkpoint.xml (earlier repair-tests.xml and repair-final.xml)
- python -m benchmarks.deterministic and python -m benchmarks.v52_accuracy
- Inline Python probes. LocalTeacher.chapter_notes on Python and musical instruments with automatic placement. Synthesizer.wav then Recognizer.transcribe on repair-asr.jsonl inputs. sounddevice.check_input_settings and check_output_settings. Isolated reference transcript replay as described in ORIGINAL_GUTS_COMPARISON.md.

### Files modified or created

- app/cognition/notebook.py
- app/cognition/study_intent.py
- app/core/trace.py
- app/education/hinglish.py
- app/education/knowledge.py
- app/education/verified_lessons.py
- app/providers/local.py
- app/providers/residency.py
- audio/microphone.py
- benchmarks/desktop_repair.py
- benchmarks/first_lesson.py
- benchmarks/lesson_followups.py
- core/ai_manager.py
- core/orchestrator.py
- core/personality.py
- docs/BENCHMARK_HISTORY.jsonl
- docs/CLASSROOM_WORKFLOW.md
- docs/CURRENT_BASELINE.json
- docs/DEVELOPMENT_PROGRESS.md
- docs/DEVELOPMENT_STATE.json
- docs/ENGINE_INTEGRATION_MAP.md
- docs/KNOWN_ISSUES.md
- docs/MODEL_REGISTRY.json
- docs/NEXT_ACTIONS.md
- docs/OPTIMIZATION_LOG.md
- docs/ORIGINAL_GUTS_COMPARISON.md
- docs/REAL_USER_ACCEPTANCE.md
- docs/UI_FUNCTIONAL_TESTS.md
- docs/VISION_REQUIREMENTS.md
- docs/test-runs/i18-baseline.jsonl
- docs/test-runs/i18-cold.jsonl
- docs/test-runs/i18-cpu-cold.jsonl
- docs/test-runs/i18-pre-integration.zip
- docs/test-runs/i18-repair-recovery.zip
- docs/test-runs/i18-warm.jsonl
- docs/test-runs/repair-1.jsonl
- docs/test-runs/repair-2.jsonl
- docs/test-runs/repair-3.jsonl
- docs/test-runs/repair-4.jsonl
- docs/test-runs/repair-5.jsonl
- docs/test-runs/repair-asr.jsonl
- docs/test-runs/repair-checkpoint.xml
- docs/test-runs/repair-final.xml
- docs/test-runs/repair-formats.json
- docs/test-runs/repair-grading.json
- docs/test-runs/repair-math.txt
- docs/test-runs/repair-reference.jsonl
- docs/test-runs/repair-summary.json
- docs/test-runs/repair-tests.xml
- docs/test-runs/repair-unseen.jsonl
- tests/test_study_intent.py
- ui/coordinator.py
- ui/dashboard.py
- ui/floating_teacher.py

## Iteration 19 ? Phase 2 partial ? 14 December 2026

Completed the original engine inspection, local and consent-gated voice routing, isolated entry smoke test, matched synthetic speech comparison, and 600-active-second local classroom with restart. The timed run used an earlier build within this iteration. The current notebook supervisor covers generation, rendering and optional diagrams. Language and exam intent, clarification, worked examples, answer hiding and timeout reporting improved. Live parity and the full supervisor remain partial.

Live transport only tested with a fake and SDK configuration. Physical devices, visible UI, independent grading, production model recovery and human speech remain open. Zero of three complete synthetic Hinglish intents. Slow generation, draft quality and final classroom fallback remain unresolved.

167 full-suite passes and nine subsequent focused passes. See [results](PHASE2_RESULTS.md) for observations, timing, errors and pending tests. The exact changed-file list is in [DEVELOPMENT_STATE.json](DEVELOPMENT_STATE.json) under files_modified. Recovery is test-runs/phase2-recovery.zip. The prior ZIP is the rollback point.

Next action ? Replay the final memorization question alone with the same three neural-network passages and Qwen3 1.7B. Record cold and warm first subtitle, load, generation, deadlines and direct correction quality. Verify timeout metrics contain no prior tokens before adjusting residency. Then compare unseen Hinglish requests with voluntary human labels.

## Iteration 20 ? 14 December 2026

Isolated the correction timeout, retained standby failures, measured CPU and automatic placement, coordinated retrieval and generation, added bounded speech recovery, draft roadmap display and notebook checks. See [measurements and commands](ITERATION_20.md). 600 active seconds completed in 607.11 s. All three timed generated replies finished, including the 1.558 s correction. Restart recovered 3/3 vectors. Final controls and educational fixes were checked separately.

Real microphone, speaker, echo, visible UI, independent grading and authorized Live tests remain open. No authorized external account and session consent were provided. Hindi recognition failed and the six development Hinglish goals scored 5/6. A real local 404 recovered from a deliberately absent tag. Actual configured-primary outages and provider failover remain unverified.

Next action ? Run .venv\Scripts\python -m benchmarks.first_lesson docs/test-runs/i21-consolidated with no concurrent inference. Check the three reviewed answers, edited notes, spoken language, first audio preparation and restart against i20-classroom. Keep timings for reviewed and generated answers separate. Then evaluate new mixed-language speech on the economics and Hindi failures with negative controls.

Exact modified files and test evidence are in DEVELOPMENT_STATE.json.

## Iteration 21 - 14 December 2026

Ran the production entry twice per trial, exercised synthetic audio controls, real local recovery with an injected absent tag, topic restoration and local report retrieval. Added compact lesson reads during indexing, bounded Hindi decoding and grounded follow-up examples. Improved comparison grounding, cancellation, multilingual controls, arithmetic and notebook validation. 600 active seconds completed with seven narrated lines, 1/2 separate practice and 3/3 vectors recovered after restart.

194 passed in 13.34 seconds. Math 100/100. Grading 110/110 on development labels. Hindi and Hinglish below target. Economics inconsistent across renders. Generated correctness and full supervisor coverage remain partial. Physical devices, visible desktop, independent grading and authorized Gemini Live are blocked.

[Evidence and commands](ITERATION_21.md). Exact changes are in DEVELOPMENT_STATE.json.

Next action - Create a paired Hinglish development WAV set with stored hashes and negative controls. Compare English and Hindi synthesis of equivalent student requests using the same mixed recognizer. Measure subject retention, wrong actions, clarification and latency before changing the decoder. Keep reserved topics untouched.

## V6 classroom checkpoint, 14 December 2026

The Windows EXE opened Setup offscreen with the microphone off. The 60-minute plan was exercised for 21.88 active seconds over two slides. The nine differentiation sections rendered. One acknowledgement, a doubt, a second explanation, pause, break, saved edits, local report and separate simulated expiry and extension were exercised. 200 tests passed in 30.12 s. The full hour, physical audio and echo, human review, cross-process slide resume, broad multilingual understanding and Live service remain unverified. General drafts can fail or mislead. No broad factual or latency acceptance is claimed. The default path now uses the V6 setup, with classic tools still accessible. See DEVELOPMENT_STATE.json for the file manifest and CLASSROOM_ACCEPTANCE_RESULTS.md for the measured workload.

## Live notes checkpoint, 14 December 2026

Prepare Smart Notes now opens the notebook on click. Real provider tokens feed a structured draft. Computed lessons publish checked sections directly. Cancellation, retry, scroll retention and teaching gates were exercised. 204 tests passed. Dendrochronology had a 1.375 s sampling gap. Standby distorted one teaching measurement. Verify the new clock on hardware. Physical voice, full LaTeX, general correctness and cross-process resume are open. One synthetic term was misrecognized. [Measurements and remaining work](LIVE_NOTES_RESULTS.md).

## Syllabus repair, 14 December 2026

The saved 464-character Cyber Security syllabus failed before generation. The same input now opens Smart Notebook immediately and reaches 28 pages in 73.889 seconds. All 27 topics were retained. The first hour covers eight, with 19 assigned to later sessions. Across three runs, all ten offscreen desktop cases reached review, waited for teaching activation and accepted the first typed acknowledgement. 220 tests passed in 16.437 seconds. See [the repair report](SYLLABUS_REPAIR.md).

The combined run stopped sampling during D after C. A notebook was saved, but the reason for the interrupted driver is unresolved. Repeat the uninterrupted sequence with a watchdog. No remaining reproduction of the reported rejection. Ambiguous prose and OCR line breaks can split incorrectly. Automatic checks do not certify every model claim. The desktop test muted audio and exercised the first acknowledgement only. Loading a plan after restarting returns to session one. Physical voice, standby timing, the earlier 1.375 s Dendrochronology sampling gap, full LaTeX and general factual accuracy remain open.

Instrument the desktop replay with a watchdog and task diagnostics, then rerun C to D and the full sequence to investigate the interrupted sampler. Save and restore the next unfinished syllabus session across process restarts. First reproduce with case I after session one, reopen the isolated data directory and assert that Chain rule is next. Keep a deliberate restart option and test legacy plans without session metadata.

### Files added or modified

- app/cognition/classroom_v6.py
- app/cognition/notebook.py
- app/cognition/syllabus.py
- benchmarks/syllabus_desktop.py
- docs/CLASSROOM_ACCEPTANCE_RESULTS.md
- docs/CLASSROOM_V6_ARCHITECTURE.md
- docs/CLASSROOM_WORKFLOW.md
- docs/DEVELOPMENT_PROGRESS.md
- docs/DEVELOPMENT_STATE.json
- docs/KNOWN_ISSUES.md
- docs/NEXT_ACTIONS.md
- docs/REAL_USER_ACCEPTANCE.md
- docs/STUDY_SESSION_SCHEMA.md
- docs/SYLLABUS_REPAIR.md
- docs/VISION_REQUIREMENTS.md
- docs/test-runs/syllabus-baseline/events.jsonl
- docs/test-runs/syllabus-before.zip
- docs/test-runs/syllabus-cont/H-notebook.png
- docs/test-runs/syllabus-cont/events.jsonl
- docs/test-runs/syllabus-final/J-notebook.png
- docs/test-runs/syllabus-final/events.jsonl
- docs/test-runs/syllabus-matrix/events.jsonl
- docs/test-runs/syllabus-matrix/notebook.png
- docs/test-runs/syllabus-physics/events.jsonl
- docs/test-runs/syllabus-recovery.zip
- docs/test-runs/syllabus-reported/events.jsonl
- docs/test-runs/syllabus-reported/notebook.png
- docs/test-runs/syllabus-tests.xml
- docs/test-runs/syllabus-verified/B-notebook.png
- docs/test-runs/syllabus-verified/C-notebook.png
- docs/test-runs/syllabus-verified/J-notebook.png
- docs/test-runs/syllabus-verified/events.jsonl
- tests/test_syllabus.py
- ui/classroom_v6.py

## V6.5 | Iteration 25 | 14 December 2026

231 tests passed including the previous 220. Seven offscreen desktop subjects reached review and teaching across runs. The saved 27-topic Cyber Security replay prepared eight sections and 26 pages in 83.582 seconds with 540 observed notebook changes. Nineteen topics remain scheduled. Two typed acknowledgements and a pause/resume were exercised. See [visual acceptance](VISUAL_NOTEBOOK_ACCEPTANCE.md) and [audio evidence](VOICE_COMPARISON_RESULTS.md).

Partial acceptance. No authorized Gemini Live comparison, human ratings, physical microphone, audible interruption or sustained device run. Generated examples can contain factual errors. Free-form Hinglish can fall back to the written answer. Long labels, narrow windows, full math layout, cross-process session continuation, the earlier C to D sampler stall and full 27-topic content review remain open.

Replay a held-out set of Hinglish questions across ten unfamiliar slides. Count meaning preservation and technical terms separately from script mixing. Inspect fallback captions and original audio side by side. Reject mistranslations before increasing language coverage. Then run the interrupted C to D sequence with watchdog diagnostics.

### Source and tests

- app/cognition/classroom_v6.py
- app/cognition/notebook.py
- app/education/visual_notes.py
- app/verification/education.py
- app/voice/synthesis.py
- app/voice/teaching.py
- benchmarks/syllabus_desktop.py
- benchmarks/voice65.py
- main.py
- tests/test_v65.py
- ui/classroom_v6.py

See DEVELOPMENT_STATE.json for every document and evidence file. The verified archive is test-runs/v65-recovery.zip.

## V7 Studio | Iteration 26 | 15 December 2026

Studio is an opt-in preview. Launch GUTS Studio.cmd from the project root. GUTS EDU.exe still opens V6.5 by default. 238 tests passed. Seven offscreen lessons reached teaching. A separate Windows physics session restored the first unfinished slide, notes, selected point, attempts and question after restart. See [acceptance results](V7_ACCEPTANCE_RESULTS.md).

The short desktop samples cannot establish sustained FPS or GPU budgets. A Cinematic transition coincided with a 179 ms event-loop gap. The GPU counter sample is sparse. Voice output was device-muted and no physical microphone or human listening test ran. The latest unfinished Studio lesson replaces the previous resume slot. Crash recovery during generation, complete math layout, general subject accuracy, long-session performance, true 3D educational models, free-form Hinglish reliability and an independent installer remain open. V6.5 limitations still apply.

Repeat the Studio dashboard mode transition with timestamped per-process GPU engines, Qt rendering callbacks and event-loop samples for 60 seconds per mode, both idle and during local inference. Isolate the 179 ms gap and compare lazy versus preloaded Crystal initialization before changing defaults. Then test seven-subject teaching in Studio with selected-object questions and physically authorized audio.

### Source and tests

- GUTS Studio.cmd
- app/education/visual_notes.py
- benchmarks/studio_lesson.py
- benchmarks/syllabus_desktop.py
- benchmarks/v7_ui.py
- tests/test_studio.py
- ui/Core.qml
- ui/Crystal.qml
- ui/classroom_v6.py
- ui/hologram.py
- ui/signal_meter.py
- ui/studio.py
- ui/visual_focus.py

See DEVELOPMENT_STATE.json for every document and evidence file. The verified archive is test-runs/v7-recovery.zip.

## Iteration 27 | 18 December 2026

Added the Tutor launcher, shared Guts conversational guidance, local delivery, one-turn page context and five reference topics. 242 tests passed. Two scripted desktop runs completed all five topics. Local delivery controls rate and gain. Human naturalness, physical microphone accuracy, live provider audio, general grading and full modules 2 through 20 remain unverified. The separate bundled GUTS EDU.exe has not been updated by this build. Replay unseen Hinglish answer paraphrases and negations via Classroom.submit. Measure false praise and missed answers, then interrupt a pending Q&A and verify no stale speech. Human listening ratings remain pending. Exact files are listed in DEVELOPMENT_STATE.json. [Report](ML_TEACHING_REPORT.md)

## Iteration 28 | 18 December 2026

Removed the six-note schema limit. Added a continuation for missing concepts, per-page examples and checks, spoken scripts, revision links, packaged voices and offline ASR selection. 248 tests passed. Tested 8 and 10 pages. Hindi and Hinglish ASR have errors and high latency. Factual corrections cover selected examples. Local speech can fall back to bilingual guidance. Clean-machine installation and human listening remain open. Replay unseen Hindi and Hinglish utterances through the packaged app. Measure technical-term errors and ASR latency before changing the model. Then audit unseen notebook topics and verify a clean Windows installation. See DEVELOPMENT_STATE.json for the exact files. [Windows release](TUTOR_RELEASE.md)

