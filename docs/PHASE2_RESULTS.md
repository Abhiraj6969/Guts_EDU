# GUTS EDU Phase 2 results

14 December 2026 · Iteration 19 · Partial

## First neural networks lesson

[Session report](test-runs/phase2-classroom/session-report.txt) · [Conversation](test-runs/phase2-classroom/conversation.txt) · [Event timings](test-runs/phase2-classroom/events.jsonl) · [Restart verification](test-runs/phase2-classroom/restart.json)

The offscreen desktop controller onboarded a fresh fictional student, imported a three-page lesson and finished 600 active seconds in 607.19 seconds of wall time. The timer excluded a pause and a break. The notebook and diagram were present by 10.98 seconds from harness start. It narrated seven lines covering inputs, weights, bias, activation, training and evaluation. Piper rendered 47 clips with 182.7 seconds of simulated playback. Markdown and GIF exports were observed in temporary storage. The report outbox was empty. A new process recovered all three finite 1,024-dimensional vectors and retrieved page two for the weighted sum.

The timed process started before the expanded notebook and final intent changes. Its results cover the earlier build. Device output, input and display were simulated. Other workloads ran concurrently.

| Interaction | Observed result |
|---|---|
| Greeting | 0.046 s to complete |
| Calculate 3×2+1 | 0.224 s to complete |
| Why train a network? | First subtitle 23.30 s, completed 27.67 s. Two sentences about adjusting weights and comparing labels |
| Training versus test examples | First subtitle 29.76 s, completed 53.34 s. Cat example, longer than requested |
| Does a network memorize every answer? | After 53.13 s the app returned notes instead of directly answering. The raw provider field repeats the previous turn and must be excluded |
| English voice | “What is a weight?” received “A weight scales one input's contribution.” |
| Hindi and Hinglish | Recognized as English paraphrases. The weight answer introduced an unsupported red-image example. Language fidelity failed |

The three explicit quiz attempts yielded one correct weight answer, one off-topic input answer and one incorrect bias answer. The two earlier recall prompts yielded one correct response and one clarification. Across all five opportunities that is two correct, one incorrect and two unresolved. Separate arithmetic practice was one correct out of two. These are scripted student outcomes. The grader separately matched 110 of 110 development labels with zero false accepts. Independent grading accuracy remains unknown.

## Desktop and speech

[Entry point](test-runs/phase2-entry.json) · [First desktop attempt](test-runs/phase2-desktop.jsonl) · [Retry and notebook text](test-runs/phase2-desktop-retry.jsonl) · [Speech comparison](test-runs/phase2-asr/replay.json)

The isolated main entry point displayed onboarding at 1.91 s, dismissed it, rendered a 3,287-character Hinglish AI lesson by 3.03 s and returned status zero. Timings start inside the harness after imports. The wider Qt test exercised stale microphone frames, mute, simulated speaker output, English voice, interrupted narration, resume, simulated device loss and recovery, Python generation, edited-note restoration and typed Hinglish.

Python exceeded 45 s. Extending observation to 135 s exposed a 66.15 s switch, including 15.17 s model load and 49.46 s generation. The draft disclosed yes/no answers and contained inconsistent guidance about print syntax. The follow-up patch removes trailing yes/no answers and requests all sections. Structural and arithmetic checks cannot guarantee factual accuracy.

Across all three speech settings the two English requests routed correctly. Each setting retained all three Hinglish topic keywords but resolved zero complete Hinglish requests. Base mixed averaged 63.65% word error across three Hinglish samples. Its clarification count rose from zero to three on transcript replay. This measures routing on known failures. The Hindi sample did not establish correct recognition. No model promotion or human accuracy claim is justified.

## Release decision

Keep the vision open. Prioritize a low-contention replay of the failed correction with accurate timeout attribution and explicit evidence of response quality. Follow with new unseen mixed-language recordings. Physical microphone, echo, speaker, visible desktop, independent evaluation, live account authorization, remote failure recovery and production model fallback remain unverified.

## Verification after diagnosis

The [second Python draft](test-runs/phase2-python.json) took 75.17 s with a 21.26 s load. It provided a roadmap but described an exercise without working it through. The subsequent renderer labels that pattern as a practice idea. The final prompt requesting input, operation and result still needs a model rerun. Timeout telemetry now replaces previous token statistics. Both changes have regression coverage. No later timed classroom has been substituted for the original evidence.

[Full suite](test-runs/phase2-checkpoint.xml) passed 167 tests in 31.66 s. [Focused tests](test-runs/phase2-targeted.xml) passed nine after the final rendering change. [Math](test-runs/phase2-math.txt) scored 100/100 at 0.743 ms median. [Development grading](test-runs/phase2-grading.json) scored 110/110. Warnings concern fitz deprecation and pytest asyncio scope.

