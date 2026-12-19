# GUTS EDU V2

GUTS is a local-first educational tutor for Windows. The desktop app has a lesson board, spoken questions, chapter notebooks and local study history. The FastAPI service provides account-isolated chat, document search, adaptive arithmetic quizzes, revision scheduling and a resilience simulator. Both use the same local inference, transcription and math modules.

## Run on this laptop

Double-click **GUTS EDU.exe** beside main.py. Keep the launcher in this folder with the installed .venv. You can create a Windows shortcut anywhere. To rebuild the launcher, run `.\scripts\build_launcher.ps1` in PowerShell.

From the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe main.py
```

For the local API and interactive reference:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --ws-max-size 650000
```

Visit **http://127.0.0.1:8000/docs**. Click **Authorize** and enter the local bearer token from `%LOCALAPPDATA%\GUTS_EDU\api-token`. The server creates it at startup. The recovery demonstration at **http://127.0.0.1:8000/demo/resilience** uses simulated provider failures.

## First-time installation

Install Python 3.12 and Ollama for Windows. In the project folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.setup_local
ollama pull bge-m3
```

Setup downloads the configured local language model, multilingual Whisper Base and two Piper voices. BGE-M3 enables multilingual dense retrieval in the API. Without it, document search uses BM25. After setup, tutoring, math, the quiz engine, document retrieval, speech recognition and narration run locally. Optional online illustration search and configured external session reports need network access.

## Local configuration

Copy settings from `.env.example` into your own `.env` as needed. Existing installations can retain their file. The student application always starts with a local teacher, including when an older configuration contains cloud keys.

| Setting | Default | Purpose |
| --- | --- | --- |
| GUTS_LOCAL_MODEL | qwen3:1.7b | Installed Ollama text model. Other supported IDs are qwen3:4b, qwen3.5:4b and gemma3:4b. |
| GUTS_CPU_ONLY | 1 | CPU inference. Set to 0 to benchmark automatic offload. |
| GUTS_START_OLLAMA | 1 | Start the installed loopback runtime if it is stopped. Set to 0 to manage the service yourself. |
| GUTS_CONTEXT / GUTS_OUTPUT | 4096 / 384 | Context window and maximum conversational output tokens. |
| GUTS_WHISPER_MODEL | base | Local multilingual transcription model. Tiny and Small also require their model files in the local cache. |
| GUTS_ENGLISH_VOICE / GUTS_HINDI_VOICE | en_US-lessac-medium / hi_IN-pratham-medium | Installed Piper voice names in the data directory's voices folder. |
| GUTS_SPEECH_RATE / GUTS_SPEECH_VOLUME | 1 / 1 | Rate from 0.5 to 2 and volume from 0 to 1. |
| GUTS_DATA_DIR | pro