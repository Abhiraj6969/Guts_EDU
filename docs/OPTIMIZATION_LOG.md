# 12 December 2026

## Iteration 1 · Local text dispatch

The previous direct-text benchmark had a 6.78 s first-text median. It included conversations with history. A new three-topic benchmark clears history between prompts and logs runtime residency. It reproduced delays up to 4.89 s before the change. That build constructed an HTTP client and called the version endpoint before every chat. Its reported queue measurement included client construction. Median elapsed time to dispatch was 257 ms even with one foreground request.

The provider now sends chat directly and attempts runtime recovery once following a connection-setup failure. It records Ollama's load, prompt evaluation and generation durations when supplied. The new loopback regression starts an unavailable endpoint, verifies one recovery, delivers two requests and checks that the healthy second request goes directly to chat. Both transport tests passed. The full suite passed 90 tests in 16.32 s.

Six live requests per build completed with zero errors. Median first text changed from 3.885 to 1.394 s; maximum from 4.888 to 3.120 s. Median dispatch overhead on the revised path fell below the provider clock resolution. Resident model counts were 1/6 before and 3/6 after. After the change, resident requests had a 0.197 s median and nonresident requests a 2.901 s median. System load, OS caches and sampled completions varied. Retain the eliminated probe and recovery test. The larger end-to-end difference needs matched residency trials. The earlier timeout occurred in the HTTP client; these runs did not reproduce it under controlled contention.

Reproduce with `.venv\Scripts\python -m benchmarks.request_profile --rounds 2`. The benchmark emits each generated answer and failure. Historical output and source hashes are in [the benchmark history](BENCHMARK_HISTORY.jsonl).

## Iteration 2 · Voice stage measurements

A live English question initially yielded first audio at 6.58 s. Recognition changed “Why” to “White”. The enhanced benchmark timestamps the first nonempty text callback, the first completed sentence and the first successful clip synthesis. A second trial transcribed the question correctly. Recognition took 2.44 s, first text arrived at 7.10 s, the first sentence at 8.41 s, and audio at 8.96 s. Model load took 4.37 s, prompt evaluation 0.27 s and first clip synthesis 0.55 s. The complete answer audio was ready at 10.29 s. Both trials missed the 3 s target. The new measurements establish a model-loading bottleneck for this trial. Speech recognition and sentence buffering also contributed. Keep the instrumentation. Physical playback, VAD, disk activity and GPU compute utilization remain unmeasured here.

Reproduce with `.venv\Scripts\python -m benchmarks.voice_turn`. [Voice stages and resource samples](test-runs/profile-voice-stages.json)

## Iteration 3 ? Timeout isolation and desktop benchmark

The previous mandatory version probe timed out against a deliberately stalled loopback version endpoint while chat remained healthy. The updated provider completed chat on the same server. A separate delayed-header test uses a 100 ms test-only read deadline. It failed once, released the slot, issued no duplicate request and completed the next turn. Historical OS or service contention remains unexplained. Three transport tests passed, followed by 91 full-suite passes in 17.07 s.

The repeated v51 desktop benchmark measured 3.39 s median first text for five direct explanations and 4.07 s for five casual turns, compared with 6.78 s and 6.04 s in the previous checkpoint. Both exceed 2 s. Greeting p95 was 16.90 ms and interruption p95 189.14 ms. This harness does not confirm continuous model residency. [Desktop results](test-runs/profile-desktop.jsonl)

## 13 December 2026 ? Local residency, desktop streaming and PDF recovery

The earlier 30 matched pairs established that Qwen3 1.7B returned its first alphanumeric partial in 0.394 s median while resident versus 4.191 s absent. Corresponding p95 values were 0.501 s and 5.167 s. Every zero lease ended with the model absent (31/31). Every ten-minute lease ended with it present (29/29). The run used CPU inference, one loopback listener, no deliberately competing app workload and 207 system counter samples. This isolates the immediate-unload setting as one cause. The historical timeout remains unexplained.

The initial lease trial stopped when another model was resident. The retry completed 18 requests. Median first partial was 3.658 s for baseline and 0.354 s with a 20-second grace interval. The baseline included 309.65 s and 1405.51 s first-text samples with most delay reported in prompt evaluation. Long clock gaps and different residency distributions prevent attribution of that difference to the code. All rows retained. Grace remains opt-in, with a 1280 MiB floor for CPU Qwen3 1.7B after a successful lease.

The classroom log ended at 569.39 s without a closing report. The earlier constrained reply painted at 15.12 s after waiting for turn completion. Short answers now stream through the sentence limiter while speech waits for the final constrained reply. A fresh offscreen Qt probe with the same question painted at 6.96 s and finished at 10.65 s. Load and prompt durations also varied. This demonstrates 3.69 s of preview before completion in that one turn. Physical display and broader desktop latency remain open.

A three-page PDF yielded seven notes and a diagram. A new process found all three nonempty 1024-dimensional vectors, retrieved page 2 with the correct weighted sum and excluded a conflicting document in both lookup paths. This was a targeted restart probe. Full timed session completion remains pending.

The developer rubric fixture improved from 107/110 to 110/110 with zero false full-credit decisions after adding scoped misconception and density patterns. Independent grading remains open. Verified math scored 100/100. The local missing-model route checks the installed inventory and memory before one same-family alternative. Controlled loopback integration covers five scenarios. Wider failover and the supervisory task graph remain incomplete.

The targeted runs passed 34 and 33 checks respectively. The complete suite passed 107 tests in 22.32 s with the fitz deprecation warning. Reproduce from the project root with the virtual environment using `python -m pytest -q`, `python -m benchmarks.first_lesson NEW_OUTPUT_DIR --index-probe` and `python -m benchmarks.lease_probe NEW_FILE.jsonl --pairs 3`. Use fresh output names.

[Raw residency summary](test-runs/i4-summary.json) ? [Lease comparison](test-runs/dec13-lease-summary.json) ? [Qt timing](test-runs/dec13-probe/events.jsonl) ? [Restart evidence](test-runs/dec13-probe/restart.json) ? [Regression](test-runs/dec13-regression.xml)

## Iteration 8 ? Timed classroom repeat

Ran `python -m benchmarks.first_lesson docs/test-runs/dec13-full` with simulated playback. The earlier trace stopped at 569.39 s. This process exited normally after the restart check. Report accounting was 600.0 active, 3.0 paused, 3.5 on break and 0.7 closing, totaling 607.2 seconds through report preparation. Closure logged at 607.27 s. The lesson produced seven narrated sections, a flowchart and the correct page 2 example 3 ? 2 + 1 = 7. Recall and quiz yielded two correct weights answers, one training clarification, one off-topic input response and an incorrect bias answer. Separate practice scored 1/2. The outbox was empty. All three finite 1024-dimensional vectors survived restart. Both searches returned page 2 first and excluded the decoy. Sixty-three rendered clips covered 231.5 seconds of simulated playback. The constrained training reply painted at 5.32 s and finished at 8.14 s. The Hindi and Hinglish probes yielded English transcripts. The Hinglish question lost the word weight. A generated example used an unseen shape class for ordinary testing. Human speech, external scientific review and instrumented shutdown remain open.

## Iteration 9 ? Request deadlines, supervision and device comparison

The two 31-token requests recorded zero queue delay and about 310 s and 1,402 s in server prompt evaluation. Their full wall durations were 312.22 s and 10,954.12 s. System samples were missing for intervals of 311.24 and 9,547.86 s. Windows recorded Modern Standby transitions in both intervals. Available memory at dispatch was 2,011 and 4,440 MiB. These traces cannot isolate paging, active compute or suspension time. The earlier version-endpoint timeout remains separate. The lease probe now records Windows awake time and preserves preparation failures. [Power events](test-runs/dec13-power.json) ? [Matched timelines](test-runs/dec13-stalls.json)

The local provider caps queue wait, connection setup, time to content, inactivity and total turn time at 20, 5, 45, 30 and 120 seconds respectively. Structured notes get 300 seconds overall and at most three attempts after foreground preemption. Configure via .env.example. The owning generator closes the stream and releases its slot. A stalled request is never replayed automatically. Deadlines can only execute when the event loop runs. Already-running synchronous thread work may finish after its caller is cancelled.

With 200 ms injected limits, queue, first response, inactivity and total failures occurred at 215, 213, 216 and 201 ms. Each permitted the next request. Controlled fallback now records a cooldown after failed replacement. Complex API evidence requests use a request-scoped dependency graph for retrieval, mathematics and validation with at most two workers. Tests cover cycles, missing prerequisites, optional and required failures, cancellation, resource exclusion and API recovery. Wider desktop worker registration and durable task resumption remain open. The complete suite passed 116 tests in 16.08 s with one fitz warning. [Targeted](test-runs/dec13-deadlines.xml) ? [Full suite](test-runs/dec13-final.xml)

The 100-request CPU workload completed with zero errors. Generated first partial p95 was 391 ms. The 20 grounded-labeled turns measured 328 ms median and 422 ms p95 against the earlier 32.94 s p95. All 20 started with a resident model and only 15 retrieved a passage. This is a component comparison with changed residency, not proof of end-to-end grounded acceptance. The separate API fixture embedded three sections and returned the expected top source and number on all four questions. Hindi and Hinglish questions received English replies. [Timing](test-runs/dec13-current.summary.json) ? [Source checks](test-runs/dec13-grounding.txt)

The first device run stopped before dispatch because the isolated harness found BGE resident after the restart check. The harness deliberately avoids disturbing a different model. After the mixed workload the retry completed nine Qwen3 1.7B requests on Windows, i5-13420H, 16,013 MiB RAM, RTX 3050 A 4,094 MiB, driver 610.91. Per mode the same gravity, ice and sound prompts used 4096 context, 384 output cap, thinking disabled and 30 s retention. CPU, automatic and eight-layer modes generated median 15.06, 81.45 and 23.60 tokens/s. Ollama reported 0, 1,706,788,125 and 676,488,806 offloaded bytes. Automatic warm first partials ranged from 32 ms to 7.76 s. Keep CPU and grace defaults pending larger, counterbalanced trials. No independent quality scores. [Device samples](test-runs/dec13-devices-retry.jsonl) ? [Hardware summary](test-runs/dec13-hardware.json)

Run with the repository virtual environment using python -m pytest -q, python -m benchmarks.v52_latency NEW.jsonl, python -m benchmarks.device_probe NEW_DEVICE.jsonl, python -m benchmarks.grounding, python -m benchmarks.deterministic and python -m benchmarks.v52_accuracy. The optional --evaluation PATH reads separate TSV labels and rejects repeated development cases. Label independence requires external review. [Manual validation](MANUAL_VALIDATION.md)

## 13 December 2026, iterations 10 through 12

- 10. Added authenticated document_only lookup with optional document and follow_up_to. Initial 39 requests failed on the controller transition into verification. Retained i10-lookup.jsonl. After repair, 30 PDF questions and four extra answers (Markdown, text, follow-up, multiple pages) passed exact passage and citation checks. Median 15.214 ms, p95 21.891 ms across 34 answers. Five separate controls passed with median 15.073 ms and p95 16.792 ms. Original multilingual API checks matched section and number 4/4.
- 11. Revised neural-network concepts and Hinglish explanations. Prompt guidance alone reproduced a mistaken suggestion that bias replaces missing values. The five generated turns took 10.24 to 28.79 seconds.
- 12. Added active skill context, held-out class checks, calculated examples and scoped English corrections. Reviewed five reply texts. Four used reviewed content, one generated the feature versus label distinction in 7.94 then 11.19 seconds. Short answers now retain the correction. The final replay precedes a wording refinement identifying the offset as trainable. Final pytest passed 119/119 in 25.53 s after that edit. Math passed 100/100 and development grading 110/110 with zero false accepts.
- Partial work includes literal English matching and short lesson references. Generated grounding latency, full desktop supervision, registry fallback, sustained GPU stability, voice and longer cross-language conversations remain open. Physical Hinglish and independent grading need human evidence. Current warnings concern fitz and pytest-asyncio defaults.
- [Raw timing summary](test-runs/i10-summary.json) and [regression](test-runs/i12-checkpoint.xml). Reproduce with python -m benchmarks.timed_grounding NEW.jsonl and python -m benchmarks.lesson_followups NEW_LESSON.jsonl using fresh output paths.

The ASGI call returns a single completed answer. First meaningful time equals completion. Retrieval completion includes request setup. Citation rendering includes validation. Model loading and prompt construction do not run for literal lookup. The older mixed workload with 15/20 hits has different inputs and cannot establish a speedup.

## Iteration 13, 13 December 2026

Added session-local topic and example state, page lookup, language preferences and scoped assessment feedback. Replayed 22 consecutive turns twice with a temporary student and real local teacher.
The four-turn default baseline began with an unavailable-model fallback. The first extended replay repeated a paragraph for the second number, copied Hindi into Hinglish and misrepresented bias as fixed. The retry calculated named quantities, preserved weight 3 across languages and returned reviewed definitions on comparison. Page 2 is marked related because the numbers differ. Two intermediate tests failed on changed example values and stale mock expectations, then five passed. Raw partial timing can include greetings. Automatic placement requested, actual residency uncontrolled. No independent scoring.

{'phase': 'Desktop reference resolution', 'raw': 'test-runs/i13-retry.jsonl', 'before': {'turns': 22, 'streamed': 15, 'total_s': 89.512, 'generated_median_s': 4.55, 'partial_median_s': 2.946, 'slowest_s': 16.272}, 'after': {'turns': 22, 'streamed': 6, 'total_s': 24.244, 'generated_median_s': 4.175, 'partial_median_s': 2.871, 'slowest_s': 5.221}, 'iteration': 13, 'date': '2026-12-13'}

## Iteration 14, 13 December 2026

Extended shared fast, smart and deep dispatch and added bounded desktop context and arithmetic workers with required result validation.
17/20 to 20/20 on developer-visible dispatch cases after comparison, authoring and multiple-source misses. Additional tests cover unseen wording, density units and invalid desktop worker results. No service calls in the routing benchmark. No change to production device defaults.

{'phase': 'Shared capability dispatch', 'raw': 'test-runs/i14-after.jsonl', 'suite': 'test-runs/i14-context.xml', 'before': {'correct': 17, 'n': 20, 'median_ms': 0.0121}, 'after': {'correct': 20, 'n': 20, 'median_ms': 0.0154}, 'tests': 125, 'seconds': 19.05, 'iteration': 14, 'date': '2026-12-13'}

## Iteration 15, 13 December 2026

Indexed the existing 11 concept records across five topics, with subject, internal provenance, available wording, example patterns and relations. The new scoped selector recognized seven examples. The previous neural-only selector recognized two without topic input. This measures selection only, not earlier end-to-end QA.
The first integration attempt broke short combined training and testing answers. Restored assessment priority and retained the failing XML. Verified out-of-scope dispatch with a mocked model.

{'phase': 'Scoped knowledge lookup', 'raw': 'test-runs/i15-after.json', 'suite': 'test-runs/i15-retry.xml', 'concepts': 11, 'targeted': 14, 'iteration': 15, 'date': '2026-12-13'}

## Iteration 16, 13 December 2026

Added exact rational checks and unit compatibility for single equations on the shared API and desktop routes and in worked examples. Six numerical assertions previously outside calculate now yield three corrections and three confirmations. Symbolic control falls through. The initial parser misread trailing 'correct' and symbolic x as units. Both have regression coverage. Exercised 84 generated examples and three unit mutations.

{'phase': 'Numerical consistency and unit checks', 'raw': 'test-runs/i16-claims.jsonl', 'suite': 'test-runs/i16-verify.xml', 'tests': 143, 'seconds': 14.92, 'iteration': 16, 'date': '2026-12-13'}

## Iteration 17, 13 December 2026

Added text language cues, multilingual number references and concept comparison using active lesson knowledge. The first replay drifted to cricket on the Roman Hindi ordinal. In the final replay, turns 3 through 6 consistently identified the second operand as weight 3. Language review found Roman Hinglish, Hindi, Roman Hinglish and English respectively. The last comparison used mixed Devanagari and English. No model calls on the final seven turns. These are developer observations on calculated and reviewed content.
Final suite 144 passed, previous checkpoint baseline 119 passed. Math 100/100 with median 0.372 ms versus 0.283 ms at iteration 12. Grading 110/110 development, zero false accepts. No physical microphone, model download or external delivery. The 22-turn replay at iteration 13 predates later routing edits. Automated reference tests run against final code.
Profiling lead for iteration 18. In i13-retry.jsonl the provider reported 2.535 to 2.860 seconds loading on five of six streamed turns. Prompt evaluation was 0.115 to 0.321 seconds across six. The first token is not a meaningful text measurement. Investigate residency before changing production defaults.

{'phase': 'Text language and ordinal references', 'raw': 'test-runs/i17-final.jsonl', 'suite': 'test-runs/i17-final.xml', 'before': {'turns': 7, 'streamed': 5, 'total_s': 69.37214}, 'after': {'turns': 7, 'streamed': 0, 'total_s': 0.00817}, 'tests': 144, 'seconds': 34.36, 'math': 100, 'math_median_ms': 0.372, 'grading_fixture': 110, 'false_accepts': 0, 'independent': False, 'iteration': 17, 'date': '2026-12-13'}

## 13 December 2026, iteration 18 and desktop integration

The owner redirected development from latency profiling to functional desktop repairs. The pre-integration ZIP includes the initial trace changes. The previous i17-recovery.zip is unchanged. No Git metadata was available.
 
The typed learning prompt previously missed _study_command and could reach generic chat. The exact reported verification response was not reproduced. Added bilingual learning intent, fragment handling, five-part AI notes, shared assessment concepts, notes-ready narration and one-level lesson restoration. The desktop mic now starts off, opens on request, reports callback activity and closes on disable. Voice interruption clears pending audio. The local mic diagnostic records four seconds in memory and displays its own transcript. Controls and limits are described in UI_FUNCTIONAL_TESTS.md and REAL_USER_ACCEPTANCE.md.
 
Before repairs, four 22-turn profiles each had six generated answers and two length stops. Observed CPU load median 0.0051 s warm and 1.5492 s cold. Automatic offload used 1,706,788,125 bytes in the controlled runs with load medians 0.0042 s warm and 2.2896 s cold. A requested grace does not guarantee placement. Under 3 GiB available, the old lease allows short grace only for recently successful foreground CPU Qwen 1.7B requests. Historical low memory at each previous request is unknown. Automatic placement reused a resident CPU runner on the baseline. These trials are not end-to-end quality or meaningful text benchmarks. No production lease defaults changed. Token-limit stops now add a visible warning or reject incomplete structured output. Automatic continuation and meaningful UI paint timing remain pending.
 
The first desktop harness stalled when synthetic input stopped. Later runs supplied timed silence. The fourth and fifth runs restored notebook edits after Python. Run five resumed line one after mute, credited it only when the silent sink finished and restored line two after switching topics. Earlier Python output had a compilation misconception. A bounded notebook check now handles that claim. General content quality is not independently verified.
 
Final regression 158 passed in 15.58 s, up from the prior 144. Development grading 110/110 without false accepts. Math 100/100. Warnings remain for fitz and pytest-asyncio. See repair-summary.json for timing and separate speech outcomes.


## Phase 2 ? 14 December 2026

Six identical synthesized recordings per condition. Base mixed, base with generic learning verbs and small mixed had median recognition times of 4.08, 4.70 and 10.68 seconds including startup and contention. Mean utterance WER over three Hinglish cases was 63.65%, 61.27% and 66.03%. Each retained three subject keywords and resolved zero exact Hinglish goals. Clarification replay improved from 0 to 3, 3 and 2 respectively. A separate Roman prompt trial distorted calculus. Default model unchanged. See test-runs/phase2-asr/replay.json. No held-out speech claim.

## Iteration 20 ? 14 December 2026

The identical correction with its three excerpts completed in 2.083 s warm on CPU and 0.456 s median with automatic placement. Embedding contention cost 8.571 s in the stress probe. Short scoped context avoids unnecessary query embeddings. Preserve explicit CPU settings. [Results](ITERATION_20.md) include the initial standby failures and scope of timing measurements.

## Iteration 21 - 14 December 2026

Two ten-subject workloads recorded 20 and 18 follow-up replies. Median completion was 1.71 s and 1.52 s, respectively. One later reply took 5.53 s. The single-prompt 0.456 s baseline cannot be generalized. See [measurements](ITERATION_21.md).

## V6.5 | Iteration 25 | 14 December 2026

231 tests passed including the previous 220. Seven offscreen desktop subjects reached review and teaching across runs. The saved 27-topic Cyber Security replay prepared eight sections and 26 pages in 83.582 seconds with 540 observed notebook changes. Nineteen topics remain scheduled. Two typed acknowledgements and a pause/resume were exercised. See [visual acceptance](VISUAL_NOTEBOOK_ACCEPTANCE.md) and [audio evidence](VOICE_COMPARISON_RESULTS.md).

Partial acceptance. No authorized Gemini Live comparison, human ratings, physical microphone, audible interruption or sustained device run. Generated examples can contain factual errors. Free-form Hinglish can fall back to the written answer. Long labels, narrow windows, full math layout, cross-process session continuation, the earlier C to D sampler stall and full 27-topic content review remain open.

## V7 Studio | Iteration 26 | 15 December 2026

Studio is an opt-in preview. Launch GUTS Studio.cmd from the project root. GUTS EDU.exe still opens V6.5 by default. 238 tests passed. Seven offscreen lessons reached teaching. A separate Windows physics session restored the first unfinished slide, notes, selected point, attempts and question after restart. See [acceptance results](V7_ACCEPTANCE_RESULTS.md).

The short desktop samples cannot establish sustained FPS or GPU budgets. A Cinematic transition coincided with a 179 ms event-loop gap. The GPU counter sample is sparse. Voice output was device-muted and no physical microphone or human listening test ran. The latest unfinished Studio lesson replaces the previous resume slot. Crash recovery during generation, complete math layout, general subject accuracy, long-session performance, true 3D educational models, free-form Hinglish reliability and an independent installer remain open. V6.5 limitations still apply.
