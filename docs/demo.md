# Local demonstration

Run from the project root after installing the local assets described in the README.

1. Start the desktop tutor. Type **solve x^2=9**. The symbolic route should return both real roots, even when Ollama is stopped.
2. Ask **Explain buoyancy in two sentences** and then **How does that explain ice floating?**. The second turn should use the conversation history. Press **Hold to talk** to interrupt narration. Headphones reduce speaker echo.
3. Upload a text, Markdown or PDF lesson. Use **find in my notes** followed by a distinctive phrase. Inspect the title, section and PDF page in **Sources**. Select **Write notes** for a local chapter notebook.
4. Start the local API and visit `http://127.0.0.1:8000/demo/resilience`. Switch between normal operation, daily quota exhaustion, server overload and disconnection. Each simulation uses mock requests and a local definition.
5. Run `python -m benchmarks.grounding` for a repeatable document-grounding demonstration. It creates a temporary account and a three-section physics handout, then checks four questions against known passages.
6. Visit `http://127.0.0.1:8000/docs` for the API schema. Read your local access token as described in the README. Generate an addition quiz, submit an answer, and inspect the mastery estimate and next review date. The revision endpoint lets you adjust that date or hide the reminder. To test selective recall, send ?My learning goal is to study geometry?, then inspect the entries in memory. Use GET and DELETE on `/api/v1/memory` to inspect and clear that API account.

The desktop database lives in the configured data directory. The API keeps a separate SQLite database for each token-mapped student. API memory deletion applies to that student's API database.

## Voice API

Connect to `/ws/voice` with the same bearer authorization as HTTP. Send one binary mono PCM16 WAV per completed utterance. The socket accepts 8–48 kHz input, up to 640,100 bytes per message and 30 seconds of audio. It returns a final transcript and an answer with source metadata. Add `?language=en&audio=1` for English WAV responses. Other language settings include `hi` and `mixed`.

With `audio=1&stream=1`, the server sends sentence metadata followed by a binary WAV for each available clip, then the complete answer. Send `{"type":"interrupt"}` or start a new utterance to cancel the previous turn. The client should discard buffered playback on interruption. Connect separately to `/ws/events` for state and tool notifications.

Run `python -m benchmarks.service` to exercise loopback HTTP and voice with synthesized input and a temporary student database.

