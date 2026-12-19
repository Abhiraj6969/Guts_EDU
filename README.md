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
| GUTS_DATA_DIR | project data folder in development | Optional writable location for study data and Piper voices. Choose a directory outside a synced folder for device-only storage. |
| GUTS_API_ACCOUNTS | generated local token | Optional JSON object mapping student account names to unique secret bearer tokens. |

Run the API with one worker. The SQLite files persist across restarts. Students can inspect, export, correct and delete their own API learning history. The desktop app uses its own study database and offers transcript inspection, correction, deletion and export. Desktop camera and screen access start disabled each session.

## Try a lesson

Type **2x + 3 = 11**, **differentiate x^3**, or **determinant [[1,2],[3,4]]** for symbolic computation. Ask a follow-up in English, Hindi or Hinglish. Use headphones or **Hold to talk** to interrupt. A typed question goes to the same local tutor and is available if speech recognition mishears a word. Type **practice linear equations** for a local adaptive quiz or **show my revision plan** to see the next review dates. Choose **Settings** to change break reminders, or say **turn off break reminders**.

Open **Session > Settings > Reports** to connect a sender and verify a student or guardian recipient. Each external submission requires review and approval. [Report setup and measured performance](docs/v51.md)

The conversation knowledge base saves the text of each new chat turn and compresses older turns in groups. Choose **Session > Save conversation history** to export the retained transcript. Old text discarded by earlier versions cannot be reconstructed. For visual topics, GUTS can search Openverse for an attributed illustration and show it in the Visuals tab.


### Chapter notebooks

Say or type **Chapter: The Water Cycle** or give a module name from your uploaded material. GUTS prepares the notebook first. You can also type a prompt into the notebook field and choose **Write notes**. Choose **Teaching mode** to hear each note followed by its explanation. The lesson moves forward after playback, pauses for a recall question every four notes, and resumes after feedback. The compact transcript keeps spoken captions available as you study. The board animates the chapter flowchart, and exporting the notebook includes its GIF. Speak clearly over narration to interrupt, or use Hold to talk if the room is noisy.

Finishing a session or ending early saves a local progress report. Open **Session > Study session reports** to review it. Pauses and breaks are excluded from active study time.


### Finding evidence and steering a lesson

Type **find in my notes momentum** for a local lookup, or open **Sources** after a grounded answer. GUTS indexes old and new uploads on demand and ranks matching passages with BM25. Source labels include the file title, section and PDF page when available. Text questions can request numbered references to those passages. The direct lookup uses words from the document. After an import, desktop indexing adds multilingual embeddings in the background when BGE-M3 is available.

During a prepared lesson, say or type **repeat that**, **explain it more simply**, **give me an example**, **pause teaching**, or **resume teaching**. Asking for a repeat or a simpler explanation raises that line's priority in the next recall question.



## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m benchmarks.deterministic
.\.venv\Scripts\python.exe -m benchmarks.grounding
.\.venv\Scripts\python.exe -m benchmarks.speech
```

See [demonstration steps](docs/demo.md) and [hardware measurements](docs/measurements.md). The speech evaluation uses synthesized audio. A person speaking through the laptop microphone can produce different results.

## Third-party components

The local runtime uses Ollama and quantized Qwen models, Faster-Whisper with CTranslate2 and bundled Silero VAD, Piper with the Lessac and Pratham voices, PySide6 and sounddevice. Retrieval uses PyMuPDF, rank-bm25, FAISS and optional BGE-M3 embeddings. SymPy handles exact math. NetworkX represents prerequisites, and the fsrs package schedules reviews. Each component and model retains its upstream license.
