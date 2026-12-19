# Desktop and local service

The Windows entry point is `main.py`. The Qt interface in `ui/` sends student actions to `core/orchestrator.py`. Desktop decisions pass through `core/ai_manager.py`; `app/providers/desktop.py` streams partial text and completed sentences. The separate FastAPI entry point is `app.main:app`. See the [launch and installation commands](../README.md).

Local capabilities include deterministic calculation, reviewed lesson templates, question-aware assessment, SQLite learning history and passage search. Uploaded text can be indexed with local embeddings. The model provider admits work through a priority slot and streams loopback Ollama responses. A connection failure before dispatch can start the local runtime and retry once. A failure after dispatch propagates to the caller. The logical router and session orchestrator implement portions of the proposed supervisor. A general verified dependency scheduler remains open.

The local voice path uses faster-whisper for recognition and Piper for synthesized WAV audio. Qt playback and device capture add boundaries outside the synthetic benchmarks. Focus timers, progress reports and the external report queue live in `focus/`. The local route can operate without an external provider. Explicitly supplied providers in the resilience simulator have separate recovery tests. [Capability inventory](MODEL_REGISTRY.json)
