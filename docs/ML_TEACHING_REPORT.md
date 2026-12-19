# GUTS EDU Tutor | 18 December 2026 | Iteration 27

## Start here

Open [GUTS EDU Tutor.exe](../GUTS%20EDU%20Tutor.exe) in the project folder. Keep main.py, the project .venv and the installed voices in place. The [launcher smoke test](test-runs/ml-launcher.json) opened Setup with Create enabled and the microphone off. The separate 483,676,381-byte GUTS EDU.exe present in this workspace remains unchanged by this build. Its bundled code may differ. To use Studio with the updated source, set GUTS_STUDIO=1 before starting the Tutor launcher.

Choose Machine Learning, Introduction to Machine Learning, Beginner, Detailed, English notes and Hinglish teaching. Leave preferences and extra syllabus blank. Try “explain in Hindi”, “explain in English”, “give another example”, “why”, “show code” or “resume”. At the marks graph, move the slider and ask “explain this graph”. The check always asks about six hours.

## What changed

The classroom adapts the conversational instructions in Guts_AI/live_voice_36.py and the fact-first, uncertainty-aware style in guts_brain.py. The shared tutor instructions run in classroom Q&A and the existing Gemini Live configuration with Fenrir. The desktop app uses local Piper by default. Original assistant credentials, automation tools, private history and profile files stay separate. No model weights changed. No external AI service was used in the desktop benchmark.

A follow-up can use the last completed exchange on the same page. Older callbacks cannot replace the current turn. The tutor uses explicit wording and recent assessment results to choose a response. Difficulty triggers shorter steps and a softer, slower local delivery. A recovered answer triggers specific feedback about what changed. Repeat errors use another analogy. Patient, focused, bright and playful delivery change local speed or gain. They cannot replicate native Gemini pitch or emotion. The existing live adapter was tested at configuration level only.

The [structured records](test-runs/ml-reference.json) cover a 20-module outline and five Module 1 topics in three teaching languages. English academic notes, spoken segments, glossary lookup, assessments and visuals are separate. Advanced notes add challenges. The other 19 modules have brief reference facts and still rely on the general workflow for full lessons. Custom preferences can use provider generation with reference context. The five-point marks model uses local linear regression. A separate scikit-learn run of the [lesson code](test-runs/ml-session/lesson.py) returned [80.](test-runs/ml-session/sklearn.txt). Six hours is extrapolation on illustrative data.

## Evidence

| Check | Result | Scope |
|---|---|---|
| [Regression suite](test-runs/ml-tests.xml) | 242 passed in 30.00 s | One fitz deprecation warning. Four focused tests passed again after formatting. |
| [Local cases](test-runs/ml-quality.json) | 140/140 | 50 reference phrase retrievals, 30 grading decisions, 20 correction checks, 20 arithmetic or spoken formula checks and 20 graph, table or code checks |
| [Tutor replay](test-runs/ml-tutor/results.json) | 5/5 acknowledged, 20 controls | Notes ready in 0.293 s, first player start in 2.556 s |
| [Studio replay](test-runs/ml-studio/results.json) | 5/5 acknowledged, 20 controls | Notes ready in 0.475 s, first player start in 2.175 s |
| [Hinglish samples](test-runs/ml-final/samples.jsonl) | 32 non-silent WAVs | First synthesis 1.600 s, remaining median 0.162 s, all-clip nearest-rank p95 0.856 s |

Both desktop runs used an isolated scripted student. Each first answer was deliberately wrong, followed by a correct retry and then acknowledgement. That gives 0/5 first attempts and 5/5 retries per run. The original failure on “supervised learning” was corrected. Pause, break, repeat and language changes returned to the same slide on each topic. One interruption during actual playback was checked per run. Qt output was device-muted. The first explanation and first correction pair used real synthesis and playback. Remaining steps used typed turns and muted speech. These were accelerated classroom tests. They do not measure human learning, a complete audible class or physical microphone performance.

[Notes](test-runs/ml-tutor/lesson.html) · [Marks graph](test-runs/ml-studio/teach-4.png) · [Code](test-runs/ml-tutor/teach-5.png) · [Session report](test-runs/ml-tutor/report.png) · [Transcript](test-runs/ml-tutor/transcript.txt)

## Speech comparison

Median caption words per minute across the seven introductory lines went from 168.6 to 174.0 on the first tuning attempt and 145.0 on the final pass. Across ten calculation and code lines the corresponding values were 175.3, 157.5 and 112.6. Individual lines still vary. Pauses between segments are extra. The p95 synthesis time increased from 0.480 s to 0.856 s in these single runs. The measurements include different durations and system load.

Compare the same sentence with [patient delivery](test-runs/ml-delivery/patient.wav) at 4.96 s and [bright delivery](test-runs/ml-delivery/bright.wav) at 4.41 s. [All five modes](test-runs/ml-delivery/results.json) include rendering times. Also hear the [opening example](test-runs/ml-final/01.wav), [calculation](test-runs/ml-final/09.wav) and [fit explanation](test-runs/ml-final/15.wav). “Patterns” and “fit” deserve particular listening review. No human clarity, pronunciation or naturalness score is available.

## Limits and next verification

The grader checks a bounded set of relationships and paraphrases. Unknown wording may route to general Q&A. Correcting a scripted answer does not establish mastery. The reference tests check expected terms and routing, with no independent expert validation. The tutor uses one prior exchange for context and does not infer inner emotions. Long-session reliability, actual Live audio, physical voice input and generalization beyond the introductory course remain open.

Next, replay unseen Hinglish answers and negations through the classroom, record false praise and missed answers, and test interruption while an answer is in flight. Obtain voluntary listening ratings before judging whether the voice sounds natural. Keep the Studio performance investigation in NEXT_ACTIONS.md.

## Reproduction and files

Use the project Python with the modules benchmarks.ml_quality, benchmarks.ml_audio, benchmarks.guts_delivery and benchmarks.ml_desktop. Supply a fresh output folder to audio and desktop runs. Set GUTS_STUDIO=1 for the Studio pass. Build the source launcher with scripts/build_launcher.ps1 -Tutor. The matching smoke test is benchmarks/launcher_v6.ps1 -Tutor.

See [DEVELOPMENT_STATE.json](DEVELOPMENT_STATE.json) for the exact file manifest and separately identified workspace changes. The pre-iteration archive predates the bundled executable and additional classic teaching pipeline files. Restore only into a separate folder. The recovery archive contains source, evidence and the Tutor launcher, excluding the separate bundle, dependencies, student storage and credentials.
