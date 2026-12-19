# GUTS and EDU architecture review

13 December 2026. The reference is the sibling Guts_AI project. start_background.bat launches start_guts.pyw which picks the highest numbered live_voice script, here live_voice_36.py. START_GUTS_BODY.bat targets live_voice_body.py. The README and requirements-overlay.txt concern the overlay. main.py is a separate assistant entry. The similarly named copy and Antigravity tree were excluded.

Static inspection parsed 248 Python files in the reference root, integrations, plugins and floating desktop subtree and 114 in the selected EDU application and test directories before edits. This was a structure inventory with targeted source review, not a line-by-line review of all historical versions or third-party packages. Reviewed the numbered live loop, body entry, launcher, brain, study, HUD call sites, memory and fallback boundaries. The reference contains many browser and automation tests, which were not executed. No private database, log, recording, environment file or credential was imported.

| Area | Original implementation | EDU implementation and compatibility |
|---|---|---|
| Spoken English, Hindi and Hinglish | PyAudio PCM goes to Gemini Live. build_system asks for matching language and natural emphasis. Transcripts arrive in pieces. | sounddevice feeds local energy VAD and faster-whisper CPU INT8. Short speech, pauses and Hindi detection can change the transcript before routing. Reuse turn boundaries and language style. Do not infer physical recognition from text. |
| Dialogue and history | play_replies combines fragments, tracks activity and flushes exchanges on turn completion or interruption. guts_memory builds recent and summarized context. | GeminiTeacherClient has similar fragment collection. The default LocalTeacher receives scoped lesson context and SQLite retrieval via AIManager. The new eight-second window joins a partial learning request to one short subject in the same session. No shared identity or databases. |
| Intent and tools | Live tool declarations, pending confirmations, slow tool tasks, HUD events and local automation. guts_brain has Gemini and Groq helpers. | DynamicCognitiveRouter, educational ToolRegistry with argument validation and local workers. Adapt intent before chat. No arbitrary program execution, purchases, external tool actions or original permission state imported. |
| Streaming and speech | Independent send_mic, play_replies and audio_player tasks. Provider audio and interruption events can overlap. | Ollama streams text. SpeakingEngine uses local Piper clips with Qt playback and native fallback. AIManager and the optional Live client have different delivery contracts. Silence during synthesis and a busy output device remain possible. |
| Mic and speaker | Continuous PyAudio input and queued output with wake and sleep states. Confirmed transcript fragments and interruption events clear pending audio. | Qt buttons control session permission, stream lifecycle, playback queue and synthesis. Generation checks discard callbacks from an old microphone. Adopted queue interruption for confirmed live text. Device removal is detected by a frame timeout and recovery requires retry. |
| Providers and recovery | Live model discovery and reconnect loop. Availability depends on authorized service access. | Local Ollama allowlist, request deadlines, missing-model retry, separate optional remote adapters. No universal recovery or automatic external fallback established. |
| UI and lessons | HUD bridge and floating character relay events. guts_study provides quiz helpers. | PySide6 and qasync own a board, notebook, companion, line tutor, concept assessment and report. Lesson playback can pause or resume without relying on the original overlay. |

## Evidence and limits

An isolated replay of the original play_replies and _flush_audio_queue functions used a synthetic session, in-memory log, disabled tools and inert HUD. Five two-fragment inputs assembled correctly and cleared queued audio. EDU handled the corresponding learning and interruption intents. See [the paired inputs](test-runs/repair-reference.jsonl). This checks event handling only. The user's preference is consistent with direct speech streaming, prompt style and prompt interruption, but a causal or speed comparison would need an authorized matched provider and hardware run. No original live service or full original process was started.

EDU measurements are in [UI functional tests](UI_FUNCTIONAL_TESTS.md). Earlier local performance probes cover manager callbacks only. No original-versus-EDU latency claim is supported.


## Phase 2 ? 14 December 2026

Read-only inspection of the sibling Guts_AI launcher traced start_guts.pyw to live_voice_36.py. The configured primary is gemini-3.8-live with gemini-2.5-flash-native-audio-preview-12-2025 among the fallback candidates. These strings establish configuration only. The google.genai async Live connection carries mono 16 kHz PCM16 in 320-frame chunks and returns 24 kHz audio. The original uses high sensitivity, 150 ms prefix, 420 ms silence, input and output transcripts, a sliding context window, queue interruption, summarized memory and tool calls.

EDU reuses its GeminiTeacherClient and fast voice configuration with EDU timing, a single configured model and no Live tools. EDU retains local lesson state and retrieval. Original private history, credentials, desktop automation, provider discovery and full memory synchronization were excluded. No authorized cloud run took place. There is no paired Live latency, cost or accuracy result.

## Iteration 20 ? 14 December 2026

Rechecked the original live_voice_36.py. PRIMARY_MODEL is gemini-3.8-live in the source. The async native audio connection uses input and output transcriptions, tool_call handling, interruption and delayed reconnect. These are code observations only. EDU keeps its tool-free network configuration and local educational dispatcher. It drops interrupted transcript fragments and retains local quiz routing. No credentials were copied, no remote session was started and no provider equivalence was established.
