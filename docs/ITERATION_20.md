# Performance recovery · 14 December 2026

## Baseline and method

The iteration 19 ZIP passed CRC and all 262 members matched before edits. Its SHA-256 was 10cf9e741ee7b9ba51af5f2283b1663be1175ec4f7944896de65818704e28fa2. No Git metadata was present. The original Guts_AI tree was read only.

The last student asked “I think a neural network memorizes every answer. Is that always true? Give me a short correction.” No model was listed before that request. Desktop context took 8.05 s. From dispatch to fallback was 45.03 s, consistent with the first-response deadline. That turn's old provider measurements were stale. The two preceding successes showed 20.63 and 21.03 s loads. Only 68,157,440 bytes of the final runner were in VRAM. There is insufficient historical telemetry to separate paging, runtime queue time, partial placement and other workloads. The timeout was left unchanged.

The [first replay](test-runs/i20-before.jsonl) and [repeat](test-runs/i20-repeat.jsonl) used the actual LocalTeacher, identical question and the three original excerpts with a fixed two-sentence instruction. These isolate model performance from Qt, context selection and history. The first partial column records the first callback containing at least five whitespace-separated words. It can include an unfinished clause. It is not a human judgment of meaningfulness. Repeated prompts may benefit from prompt caching.

| Condition | First partial, s | Completion, s | Ollama load, s |
|---|---:|---:|---:|
| CPU cold repeat | 3.685 | 6.109 | 2.054 |
| CPU warm repeat | 0.347 | 2.083 | 0.005 |
| Automatic cold initial | 4.085 | 4.496 | 3.628 |
| Automatic cold repeat | 2.270 | 2.543 | 1.903 |
| Automatic warm repeat, median of three | 0.114 | 0.456 | 0.004 |
| Background notebook started | 0.197 | 0.575 | 0.004 |
| Concurrent synthetic speech | 0.322 | 0.701 | 0.089 |
| Concurrent embedding request | 8.209 | 8.571 | 7.778 |

The initial CPU requests failed at 1546.735 and 312.167 elapsed seconds during two [Windows standby intervals](test-runs/i20-power.txt). Their exact awake durations were unavailable. The repeat measured awake time separately. The notebook background job was cancelled after the foreground response. Its completion is unverified in that probe. The embedding stressor bypassed normal background admission to isolate contention. An observed resident GPU model disappeared from VRAM during the transition despite its remaining lease. Automatic retries after timeouts remain disabled.

On this host automatic placement used 1,706,788,125 bytes of VRAM for Qwen3 1.7B. The application now allows automatic placement by default for this model when no environment override is set. Existing explicit CPU choices remain authoritative. The historical peak of 81.45 tokens/s is a separate observation. The new run did not reproduce a 20 s load under controlled conditions.

## Desktop changes

One session manager owns admission for local chat, document context, structured notes and indexing. It tracks speech activity, suppresses optional previews under load, carries recovery state, and provides on-demand residency observations. It does not reserve VRAM, control other processes or make Ollama keep a lease. Small scoped lessons of up to three passages and 1,600 characters can supply the complete reference without a second embedding model. Explicit document queries retain ranked retrieval. The manager still needs cross-process and low-memory validation.

[Offscreen main entry](test-runs/i20-entry.json) rendered a Hinglish lesson at 0.406 s after harness initialization. [Generated Python draft](test-runs/i20-desktop.jsonl) showed a six-part outline at 3.30 s after the switch and completed at 9.05 s. It contained a broken string example, a heading without a solution and an incorrect claim about spaces. This was a quality failure. The [final desktop run](test-runs/i20-desktop-final.jsonl) used a local introductory Python 3 module with an explicit calculation and completed the switch in 0.070 s. This is a distinct path from generated content. Specific requests and source-based notebooks still need generation. The renderer exposes actual process stages and shows a generated draft outline when the complete roadmap array is available.

## Speech

[Prompt pilot](test-runs/i20-asr.jsonl), [first replay](test-runs/i20-speech.jsonl) and [second replay](test-runs/i20-speech-replay.jsonl) used local synthetic voices. Mixed recognition still uses mono PCM16 resampled to 16 kHz, language detection, VAD and CPU int8 transcription. A single prompted Roman-script retry is available for ambiguous learning verbs. The subject must occur in the original decode. Do not infer general performance from a tuned fixture.

| Group | Correct learning goals | Keyword retained | Mean utterance word error |
|---|---:|---:|---:|
| Saved Hinglish | 3/3 | 3/3 | 20.95% |
| Additional synthetic Hinglish after tuning | 2/3 | 2/3 | 41.67% |
| Saved English | 2/2 | 2/2 | 0% |
| Saved Hindi | 0/1 | 0/1 | 100% |

Additional probes were used during development. Neither control launched a lesson. The negative physics request still triggered clarification. Economics and Hindi AI required clarification. Across these six Hinglish requests 5/6 correct is below 90%. No human label or physical audio result is implied.

## Iteration 20 ? 14 December 2026

### Classroom evidence

[Conversation](test-runs/i20-classroom/conversation.txt) ? [Notebook](test-runs/i20-classroom/notebook.txt) ? [Events](test-runs/i20-classroom/events.jsonl) ? [Report](test-runs/i20-classroom/session-report.txt) ? [Restart](test-runs/i20-classroom/restart.json)

One fresh profile, local automatic placement, real offscreen Qt controller, synthetic input and timed silent playback. No other benchmark ran concurrently. The lesson finished at 607.11 seconds with 600 active, about three paused and 3.9 on break. It narrated seven lines, rendered 54 clips with 232.6 seconds of simulated playback, exported Markdown and GIF, generated a report and left zero items in the outbox. A new process found three finite 1,024-dimensional vectors and the relevant page. Two of five scripted assessment responses were correct, one incorrect, one off topic and one needed clarification. Arithmetic practice scored one of two. These reflect scripted student behavior.

| Question | Prior completion | Current first phrase | Current completion |
|---|---:|---:|---:|
| Greeting | 0.046 s | Direct | 0.036 s |
| Calculate 3?2+1 | 0.224 s | Direct | 0.023 s |
| Why train? | 27.67 s | 2.377 s | 3.075 s |
| Training and testing | 53.34 s | 0.317 s | 2.741 s |
| Does a network memorize every answer? | 53.13 s to fallback | 0.281 s | 1.558 s |

The last answer had a normal stop, 0.004 s load, approximately 0.001 s context selection and 0.194 s to first offscreen paint. All three generated timed answers completed. Prior results had concurrent workloads and different memory conditions. The improvement cannot be attributed solely to software. Timing of audible speech and human perception remains unknown.

Quality review found several problems. The model gave a longer example than requested, omitted the possibility of memorization, and treated bigger weights as synonymous with importance. The Hindi and Hinglish probes became English paraphrases. Follow-up changes apply the existing reviewed lesson path to explicit memorization claims, compact train/test comparisons and questions about weights. The [recorded question replay](test-runs/i20-review.json) uses reviewed text and seeded context. Its speed cannot be presented as generation throughput. The timed process preceded the expanded classroom action dispatcher and these final educational corrections. Recheck them in a future consolidated run.

### Local recovery and draft inspection

The [runtime probe](test-runs/i20-runtime.jsonl) injected an absent tag and a temporary alternate mapping in the test process. Actual Ollama transport switched to installed Qwen3 1.7B, recorded the missing-model cooldown and preserved four messages over two replies about condensation. Both answers took under three seconds. No installed model was removed. This verifies a controlled missing-model path, not failure of the actual configured primary or every outage.

Two further generated subjects produced outlines in 1.19 and 1.31 seconds and finished assembly in 6.91 and 7.64 seconds. The first Python functions example had an invalid one-line definition and call. The optics draft contradicted itself about convex lenses and missed normal incidence. The [replay](test-runs/i20-review.json) repairs an unambiguous Python line break, parses code without running it and checks the stated Snell calculation at 22.1 degrees. Other factual errors can still pass structural checks. The original generation traces are preserved. Earlier review attempts exposed a comparison routing ambiguity and a literal escaped newline. Both were fixed before the recorded replay.

### Commands and scope

From the project root in PowerShell, use fresh paths for any repeat. These are the primary commands used in this iteration. The initial replay preceded the addition of the awake clock. The two scripted speech replays used different revisions of the ambiguity filter. The initial generic prompt pilot is preserved in i20-asr.jsonl.

```powershell
$py = ".\.venv\Scripts\python"
& $py -m benchmarks.recovery20 docs/test-runs/i20-before.jsonl cpu-cold cpu-warm auto-cold auto-warm notes voice index
& $py -m benchmarks.recovery20 docs/test-runs/i20-repeat.jsonl cpu-cold cpu-warm auto-cold auto-warm auto-warm auto-warm
& $py -m benchmarks.speech20 docs/test-runs/i20-speech.jsonl
$env:GUTS_CPU_ONLY="0"
& $py -m pytest -q --tb=short --junitxml=docs/test-runs/i20-tests.xml
& $py -m benchmarks.phase2_entry docs/test-runs/i20-entry.json
& $py -m benchmarks.desktop_repair docs/test-runs/i20-desktop.jsonl
& $py -m benchmarks.speech20 docs/test-runs/i20-speech-replay.jsonl
& $py -m benchmarks.desktop_repair docs/test-runs/i20-desktop-final.jsonl
& $py -m benchmarks.first_lesson docs/test-runs/i20-classroom
& $py -m benchmarks.recovery_runtime docs/test-runs/i20-runtime.jsonl
Remove-Item Env:GUTS_CPU_ONLY
& $py -m benchmarks.phase2_entry docs/test-runs/i20-tools.json
& $py -m pytest -q --tb=short --junitxml=docs/test-runs/i20-final.xml
& $py -m benchmarks.review20 docs/test-runs/i20-review.json
& $py -m pytest -q --tb=short --junitxml=docs/test-runs/i20-checkpoint.xml
& $py -m benchmarks.desktop_repair docs/test-runs/i20-controls.jsonl
& $py -m benchmarks.phase2_entry docs/test-runs/i20-entry-final.json
```

Live access was never attempted. EDU has no demonstrated authorized eligible provider session. No private history was copied. The local contracts are invoked from desktop input and completed transcripts, not external tool declarations. End-to-end provider switching, physical output, echo cancellation, independent assessment and broad multilingual accuracy remain unverified.


### Final verification

[167 tests passed in 13.71 seconds](test-runs/i20-checkpoint.xml). [Final offscreen entry and tool checks](test-runs/i20-entry-final.json) exited cleanly. [Final desktop exercise](test-runs/i20-controls.jsonl) reached the Hinglish lesson after restoring edited notes. The full timed session used the earlier integration build in this same iteration. Warnings remain for fitz deprecation and pytest asyncio scope. The historical 100/100 math and 110/110 development grading fixtures are retained from iteration 19. They were not independently rescored here.
