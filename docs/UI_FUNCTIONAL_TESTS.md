# Desktop functional evidence

13 December 2026. Run from the EDU root with the repository virtual environment. Use a new output filename each time.

    $env:GUTS_CPU_ONLY='0'
    .\.venv\Scripts\python -m benchmarks.desktop_repair docs/test-runs/new-replay.jsonl

The harness constructs the production GutsOrchestrator and PySide6 widgets on qasync, starts an isolated student session, emits text submission signals and clicks buttons. It disables WebEngine and physical playback, uses synthetic microphone frames, locally installed Piper and Whisper, and a silent sink for prepared audio. No student recording is required. All times are offsets from harness startup unless stated otherwise.

| Exercise | Observed evidence | Limits |
|---|---|---|
| Start, disable and retry mic | First frame changed Starting to Listening. Disable closed the virtual input. A stale callback from the old stream was ignored. Simulated missing device produced Retry mic. | Default Windows formats passed a capability check. No physical disconnect tested. |
| Typed AI request with voice off | Submitted at 0.185 s, readiness at 0.298 s, five notes and a diagram object. No narration credited. | Widget content checked. No physical paint measurement. |
| Spoken request | Synthetic audio passed through the capture callback, VAD and local ASR. Transcript at 2.866 s, notes ready at 2.970 s, first teaching line entered at 3.213 s. | The 104 ms interval starts after transcription. It is not speech-to-answer latency. |
| Speaker test and interruption | Real synthesized clips reached the test sink. Mute stopped teaching and left zero lines credited. Hinglish resume restarted the interrupted line. Exactly one line credited before the second mute. | No audible output verified. |
| Four-second microphone test | Returned the expected transcript, kept chat request count unchanged and released the temporary input. | Real recognition of synthetic speech. No physical microphone used. |
| Change subject and return | Generated Python notes with local inference. Restored AI, editor changes and zero-based position 1. | One prior lesson, within the same session. |
| Hinglish | Typed introductory request produced Roman Hinglish notes. The separate synthetic speech probe lost words. | Recognition needs improvement and human validation. |

Raw runs are [first attempt](test-runs/repair-1.jsonl), [continuous frames](test-runs/repair-2.jsonl), [diagnostic](test-runs/repair-3.jsonl), [topic switch](test-runs/repair-4.jsonl) and [resume](test-runs/repair-5.jsonl). The first attempt timed out because the simulated device stopped supplying frames. The watchdog closed it. Later runs fed timed silence between utterances. The diagnostic result was shown in the companion, outside normal chat.

The benchmark label transcript also appears on a typed Hinglish request because its observer wraps the shared study command. The preceding chat event and test source identify the channel. See [speech-only probe](test-runs/repair-asr.jsonl) and [device formats](test-runs/repair-formats.json).

## Phase 2 desktop ? 14 December 2026

See [results and traces](PHASE2_RESULTS.md). Run benchmarks.phase2_entry with a fresh output JSON path, then benchmarks.desktop_repair with a fresh JSONL path. Both use isolated offscreen Qt. The second script now measures Python up to 135 seconds while reporting whether it satisfied the original 45-second limit. The observed 66.15 seconds failed that limit. No visible desktop or physical audio sign-off.

## Iteration 20 ? 14 December 2026

The real main entry point ran offscreen with a temporary profile and muted speaker. i20-tools.json records actual Qt input, section retrieval from the notebook, diagram request, local report, quiz and end-lesson controls. i20-desktop-final.jsonl records device simulation, interrupted automatic lessons, edited notes restored after topic switching, and typed Hinglish. Neither is physical acceptance.

## Iteration 21 - 14 December 2026

Ran the production entry twice per trial, exercised synthetic audio controls, real local recovery with an injected absent tag, topic restoration and local report retrieval. Added compact lesson reads during indexing, bounded Hindi decoding and grounded follow-up examples. Improved comparison grounding, cancellation, multilingual controls, arithmetic and notebook validation. 600 active seconds completed with seven narrated lines, 1/2 separate practice and 3/3 vectors recovered after restart. [Production entry trace](test-runs/i21-recheck.jsonl).
