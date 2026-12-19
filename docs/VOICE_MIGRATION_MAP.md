

## V6.5 | Iteration 25 | 14 December 2026

| Reference file and function | Runtime and behavior | Classroom path, adaptation and evidence | Status |
|---|---|---|---|
| live_voice_36.py is_goodbye | Python, eight-second fragment join | Classroom.submit calls TurnBuffer.submit with monotonic time and slide ID for partial questions. The replay joined what is and consent? in one question. | REQUIRES_ADAPTER implemented |
| live_voice_36.py build_system | Gemini Live, language matching and delivery guidance | Classroom.ask uses selected language and lesson data. teaching.plan controls local pacing. English drift reproduced. | REQUIRES_ADAPTER partial |
| live_voice_36.py send_mic, play_replies, _flush_audio_queue, audio_player | PyAudio and Gemini Live with provider interruption events | Local manual capture, CPU ASR, SpeakingEngine.stop_speaking and Qt playback already cancel pending work. No always-on capture. Hardware comparison open. | ALREADY_INTEGRATED behavior only |
| guts_voice_engine.py build_fast_live_config, get_ranked_voice_models | google.genai, Fenrir, 120 ms prefix and 350 ms silence in helper, conditional affective mode | Separate from main loop settings. Optional remote adapter requires eligible authorized access. No provider audio benchmark. | PROVIDER_DEPENDENT / AUTHORIZATION_BLOCKED |
| guts_voice_patch.py speak_telemetry and guts_voice_persona.py _play_mp3_windows | Edge or Windows media playback and tool reports | No telemetry or file playback imported. EDU uses local generated WAV buffers. | UNNECESSARY |
| apply_sleep_phrase_patch.py and apply_wake_sleep_patch.py | Versioned assistant command regex | Lesson commands use reviewed input, no wake or sleep automation. | INCOMPATIBLE |

Runtime path is Classroom.say to SpeakingEngine.speak, _drain, _prepare, Synthesizer.wav, teaching.plan and Piper, then Qt _play. The muted desktop replay checks the dialogue and queue gates. The WAV benchmark invokes the actual synthesizer separately. Neither establishes physical output quality.
