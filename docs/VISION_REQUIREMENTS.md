# Vision acceptance matrix

Checkpoint date 14 December 2026. TESTED describes the cited workload. VERIFIED applies only to the acceptance condition written in that row. IN_PROGRESS identifies missing evidence or implementation. Historical classroom results use the saved synthetic first lesson. All independent human judgments remain open.

| ID and requirement | Implementation | Acceptance condition | Evidence and remaining gap | Status |
|---|---|---|---|---|
| 1 Natural conversation | app/providers/desktop.py | Relevant multi-turn replies | i21 same-image comparison after prompt fix. Unseen dialogue accuracy is open | IN_PROGRESS |
| 2 Interactive speed | app/providers/local.py | Warm first meaningful text median ≤2 s | i21 provider median first partial 0.168 s over 20. Desktop and provider measures differ | IN_PROGRESS |
| 3 Context | core/ai_manager.py | Recall prior turn accurately | phase2-desktop-retry.jsonl restored edits and line two. Multi-lesson stack pending | TESTED |
| 4 English, Hindi, Hinglish | app/voice/local.py | Held-out Hinglish keyword ≥80%, intent ≥90% | i21 reserved synthetic voice matched 1/10 Hinglish and 0/10 Hindi. Human labels missing | BLOCKED |
| 5 Mathematics | app/verification/math.py | All 100 deterministic fixtures exact | 100/100 math fixture at iteration 14. i16-verify.xml covers unit, decimal, equation and symbolic handoff tests | VERIFIED |
| 6 Science explanations | app/education/verified_lessons.py | Correct answers across reviewed subjects | i21 observed Java, Python and database errors. Limited checks added | TESTED |
| 7 Classroom | core/orchestrator.py | Finish a lesson and retain outcomes | 600 active seconds completed with seven narrated lines, 1/2 separate practice and 3/3 vectors recovered after restart. | IN_PROGRESS |
| 8 Adaptive teaching | education/adaptive_learning.py | Adapt practice to scored skills | test_adaptive_learning and classroom, learning gains unmeasured | TESTED |
| 9 Grading | app/education/assessment.py | Independent ≥98%, zero false full credit | 110/110 development labels. Independent educator labels unavailable | BLOCKED |
| 10 Personalized explanation | core/ai_manager.py | Respect learner profile and level | Beginner follow-up exercised, comparative quality pending | IN_PROGRESS |
| 11 Read documents | app/retrieval/documents.py | Extract text and preserve references | test_document_reader and source lookup, damaged-file coverage incomplete | TESTED |
| 12 PDF teaching | education/line_by_line_tutor.py | Teach uploaded pages with navigation | test_upload_teaching, broader corpus pending | TESTED |
| 13 Grounded answers | app/retrieval/evidence.py | Correct refs and first text p95 ≤5 s | i10-lookup-retry.jsonl 34/34 extractive p95 21.891 ms, 5/5 controls. i10-original.jsonl 4/4 source and number. Generated p95 open | IN_PROGRESS |
| 14 Smart Notes | app/cognition/notebook.py | Produce consistent reusable lesson notes | Explicit solution steps and results required. 9/10 modules assembled on second run | TESTED |
| 15 Diagrams | education/chapter.py | Validate labels and relationships | Reviewed neural flow revised. Diagram rendering and independent relationship review pending | IN_PROGRESS |
| 16 Worked examples | app/education/verified_lessons.py | Match calculation and explanation | AI fruit example 8/10 and neural weighted sum 7 checked. General coverage pending | TESTED |
| 17 Quizzes | app/education/practice_store.py | Record lesson answers and revision topics | Five classroom observations, separate practice recorded | TESTED |
| 18 Progress | storage/learning_profile.py | Persist scores across sessions | Skill scores in report, longitudinal calibration pending | TESTED |
| 19 Session memory | storage/memory.py | Restore scoped context after restart | test_memory_brain and integration/test_local_memory, extended restart pending | TESTED |
| 20 Retrieval | storage/passage_search.py | Retrieve relevant pages and persist all session vectors | Timed classroom restored 3/3 vectors, page 2 first in both paths, conflicting document excluded | VERIFIED |
| 21 Classification | app/cognition/router.py | Select only capabilities required | test_study_intent.py and repair-5.jsonl. Developer examples only | TESTED |
| 22 Specialized workers | app/cognition/supervisor.py | Dispatch appropriate tools with bounded concurrency | API and desktop share manager policy within a process. Full integration open | IN_PROGRESS |
| 23 Supervision | app/cognition/supervisor.py | Validate required worker outputs before completion | API and desktop barriers tested. Cancellation of synchronous work, broader workers and durable state pending | IN_PROGRESS |
| 24 Capability routing | app/cognition/router.py | Choose a compatible model or tool | Math dispatch tested, registry-wide selection pending | IN_PROGRESS |
| 25 Fallback | app/resilience/session_route.py | Bounded compatible failover preserving context | i21 real local recovery with injected missing tag. Cloud unavailable | IN_PROGRESS |
| 26 Offline inference | app/providers/local.py | Complete local inference without paid calls | Loopback benchmark completed, disconnected installation test pending | TESTED |
| 27 Resources | app/core/resources.py | Bound queue and preserve foreground under load | i21 broad2 hardware snapshots. Sustained pressure limits open | IN_PROGRESS |
| 28 Voice turns | app/voice/session.py | First audio median ≤3 s, physical validation | repair-5.jsonl local four-second mic test. Virtual capture, silent playback. Hardware pending | IN_PROGRESS |
| 29 Stream text | app/providers/desktop.py | Deliver actual text and cancel safely | Offscreen constrained preview 6.96 s vs completion 10.65 s, physical validation pending | TESTED |
| 30 Stream speech | app/voice/stream.py | Synthesize while generation continues | Voice-turn WAV measured, latency target pending | TESTED |
| 31 Interruptions | audio/playback.py | Synthetic p95 <250 ms and stale playback discarded | repair-5.jsonl mute and resume with sink. Physical barge-in pending | TESTED |
| 32 Focus assistance | focus/timer.py | Student can pause, resume and finish | test_focus_timer and timed classroom, optional device paths pending | TESTED |
| 33 Session reports | focus/session_reporter.py | Report measured time and scores separately | 607.2 s reconciled through report preparation. Five lesson observations and separate practice retained | VERIFIED |
| 34 Approved sharing | focus/report_queue.py | Only approved recipients receive reports | Classroom outbox empty, authorized delivery integration pending | IN_PROGRESS |
| 35 Recovery | app/providers/runtime.py | Bound recovery and release cancelled work | Deadline, cancellation, slot release and next request pass. Standby attribution open | TESTED |
| 36 Desktop UI | ui/coordinator.py | Responsive and accessible during inference | i21-recheck offscreen production entry and restart. Physical display pending | IN_PROGRESS |
| 37 Reporting integrity | benchmarks/ and docs/test-runs/ | Preserve raw samples, errors and conditions | Power events correlated and awake timer added. Independent audit pending | IN_PROGRESS |
| 38 Uncertainty | app/education/assessment.py | Request clarification appropriately | Five extractive controls passed including ambiguity and absent evidence. Free dialogue uncertainty pending | IN_PROGRESS |

## V6 classroom checkpoint, 14 December 2026

The 38 legacy rows are historical evidence for their original paths. V6 phases 1-3 have partial audit and guard coverage. Phases 4-8 have a desktop implementation with limited syllabus planning and custom validation. Phases 9-12 have restricted symbolic proofs, a quadratic graph and per-section checks. Phases 13-19 have manual slides, notes and alternative explanations. Phases 20-24 have reviewed dictation, timer, local report and shared model access. Phases 25-28 have partial offscreen evidence and checkpointing. The full hour, physical audio and echo, human review, cross-process slide resume, broad multilingual understanding and Live service remain unverified. General drafts can fail or mislead. No broad factual or latency acceptance is claimed.

## Live notes checkpoint, 14 December 2026

Live notebook path tested on four subjects. Dendrochronology had a 1.375 s sampling gap. Standby distorted one teaching measurement. Verify the new clock on hardware. Physical voice, full LaTeX, general correctness and cross-process resume are open. One synthetic term was misrecognized. [Measurements and remaining work](LIVE_NOTES_RESULTS.md).

## Syllabus repair, 14 December 2026

The saved 464-character Cyber Security syllabus failed before generation. The same input now opens Smart Notebook immediately and reaches 28 pages in 73.889 seconds. All 27 topics were retained. The first hour covers eight, with 19 assigned to later sessions. Across three runs, all ten offscreen desktop cases reached review, waited for teaching activation and accepted the first typed acknowledgement. 220 tests passed in 16.437 seconds. See [the repair report](SYLLABUS_REPAIR.md).

The combined run stopped sampling during D after C. A notebook was saved, but the reason for the interrupted driver is unresolved. Repeat the uninterrupted sequence with a watchdog. No remaining reproduction of the reported rejection. Ambiguous prose and OCR line breaks can split incorrectly. Automatic checks do not certify every model claim. The desktop test muted audio and exercised the first acknowledgement only. Loading a plan after restarting returns to session one. Physical voice, standby timing, the earlier 1.375 s Dendrochronology sampling gap, full LaTeX and general factual accuracy remain open.

## V6.5 | Iteration 25 | 14 December 2026

231 tests passed including the previous 220. Seven offscreen desktop subjects reached review and teaching across runs. The saved 27-topic Cyber Security replay prepared eight sections and 26 pages in 83.582 seconds with 540 observed notebook changes. Nineteen topics remain scheduled. Two typed acknowledgements and a pause/resume were exercised. See [visual acceptance](VISUAL_NOTEBOOK_ACCEPTANCE.md) and [audio evidence](VOICE_COMPARISON_RESULTS.md).

Partial acceptance. No authorized Gemini Live comparison, human ratings, physical microphone, audible interruption or sustained device run. Generated examples can contain factual errors. Free-form Hinglish can fall back to the written answer. Long labels, narrow windows, full math layout, cross-process session continuation, the earlier C to D sampler stall and full 27-topic content review remain open.

## V7 Studio | Iteration 26 | 15 December 2026

Studio is an opt-in preview. Launch GUTS Studio.cmd from the project root. GUTS EDU.exe still opens V6.5 by default. 238 tests passed. Seven offscreen lessons reached teaching. A separate Windows physics session restored the first unfinished slide, notes, selected point, attempts and question after restart. See [acceptance results](V7_ACCEPTANCE_RESULTS.md).

The short desktop samples cannot establish sustained FPS or GPU budgets. A Cinematic transition coincided with a 179 ms event-loop gap. The GPU counter sample is sparse. Voice output was device-muted and no physical microphone or human listening test ran. The latest unfinished Studio lesson replaces the previous resume slot. Crash recovery during generation, complete math layout, general subject accuracy, long-session performance, true 3D educational models, free-form Hinglish reliability and an independent installer remain open. V6.5 limitations still apply.

## Iteration 27 | 18 December 2026

Partial. Verify original-style dialogue, pronunciation, interruption and assessment with independent learners. Local delivery controls rate and gain. Human naturalness, physical microphone accuracy, live provider audio, general grading and full modules 2 through 20 remain unverified. The separate bundled GUTS EDU.exe has not been updated by this build. [Report](ML_TEACHING_REPORT.md)

## Iteration 28 | 18 December 2026

Partial evidence for notes depth, offline speech and a selected runtime below 20 GB. Hindi and Hinglish ASR have errors and high latency. Factual corrections cover selected examples. Local speech can fall back to bilingual guidance. Clean-machine installation and human listening remain open. [Windows release](TUTOR_RELEASE.md)

