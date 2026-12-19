# Classroom requirements audit | Iteration 29 | 18 December 2026

Open [GUTS Tutor.exe](../dist/GUTS%20Tutor/GUTS%20Tutor.exe) and keep its _internal folder together with the executable. The older root bundle is unchanged. The local FastAPI service runs separately. It has independent authenticated account storage. Desktop profiles stay on this Windows user account.

## Feature coverage

| Requested area | Current behavior | Remaining work |
|---|---|---|
| Student profile | The [setup screen](test-runs/study-tools/profile.png) saves name, level, optional institution and teaching language. The API supports authenticated GET, PUT and DELETE on /api/v1/profile with JSON validation and per-account SQLite. | Desktop and API profiles do not sync. The desktop uses a single local profile. |
| Subject, chapter and language | Topic accepts a chapter, syllabus import remains available, and language preferences guide teaching. Mathematics, science, programming, history and language prompts have subject rules. Other subjects use general instructions. | No PostgreSQL backend. Subject rules are limited. |
| Detailed and overview notes | Local Qwen via Ollama generates structured pages with questions and examples. See [the previous notes evaluation](TUTOR_RELEASE.md). | Groq and Llama 3 are absent. Generated accuracy across arbitrary topics is unverified. |
| Interactive teaching | Each page has a check, replay and simplification. Questions can retrieve another relevant page using word overlap. The API also has document retrieval. Missed quiz topics encourage simpler examples. | Local retrieval can miss paraphrases. No LangChain or Supabase. Open-ended grading remains limited to supported lessons. |
| Revision and quiz | Quick revision prioritizes previously missed concepts. A [quiz](test-runs/study-tools/quiz.png) checks up to five definition matches from actual pages, explains the answer and stores each attempt separately from slide acknowledgements. | A single distinct definition gives a recall prompt only. Generated matching questions do not measure transfer or mastery. |
| Focus mode | Opt in before starting. Every eight seconds the app checks the active window title for known distractions. Three consecutive reminders on the same title [pause and cover the classroom](test-runs/study-tools/pause.png). Resume returns to teaching. Only warning counts enter reports. | This does not lock Windows, close apps or reliably classify all non-educational activity. Tests supplied artificial titles. |
| Guardian reporting | Finish and save, then select Guardian report. Review or edit the summary and save [text](test-runs/study-tools/guardian.txt) or an unaddressed unsent email draft. The classic tools contain separate verified-recipient SMS and email queue code. | No automatic scheduled delivery or SendGrid connection. No external messages were sent. Titles and topic names can contain user text, so review the draft. |
| Reasoning | The existing local model gets current-page facts, a prior exchange, relevant notes and learning signals. Existing calculation checks remain. | No new model training or guarantee of human-level reasoning. |
| Voice generation | Local Piper voices support English and Hindi with mixed Hinglish pronunciation. Speaking pace has three settings. | Native cloud voice equivalence and subjective naturalness remain unverified. |
| Persistent memory | Desktop SQLite stores preferences and quiz outcomes. Saved reports and notes remain local. API history is account-specific. | Full cross-session desktop dialogue recall is incomplete. |
| Personality | Existing GUTS tutor instructions support concise explanations, examples and context-sensitive delivery. | Voice identity and language fidelity vary by topic. |
| Real-time interaction | Playback can be interrupted. The event stream now releases both outstanding tasks when a client disconnects. | No latency guarantee. Earlier Hindi and Hinglish recognition was slow. |
| Context management | The latest 200 quiz outcomes per course inform revision ordering. Name, institution, level, subject and topic scope this history. Institution and student name are excluded from the personalization prompt. | Desktop course matching is not authentication. A renamed profile creates a different history key. |
| Emotional response | Explicit cues such as confusion and recent errors change guidance and speech delivery. | Rule-based cues are not a validated sentiment model. |
| Voice cloning | Existing synthetic voices, pacing and tone controls remain available. | No cloned identity or custom voice training. No authorized speaker recording was supplied for this task. |

## Verification

- The [final test suite](test-runs/study-tests.xml) passed 252 tests in 22.34 seconds with a fitz deprecation warning. The API tests cover profile isolation, validation, deletion and WebSocket reconnection. A prior run failed during disconnect. A separate 30-cycle loop and a ten-cycle regression passed after cleanup.
- [Default classroom](test-runs/study-tools/results.json) and [Studio](test-runs/study-studio/results.json) used isolated synthetic sessions. Both deliberately answered one question incorrectly, then four correctly, with zero page acknowledgements. Both paused after three simulated warnings and resumed. This tests scorekeeping and controls. It is not evidence of student learning.
- The desktop replay checked that the stored report and [guardian preview](test-runs/study-tools/guardian.png) reflected the quiz, and that the exported email was unsent with no recipient. No physical device controls or third-party delivery were tested.
- The [packaged EXE diagnostic](test-runs/study-tools/tutor-check.json) confirmed the new controls, mic off at startup, speech synthesis in all three modes and a synthetic English transcription. The full interaction replays ran against the source desktop. [Measured selected runtime](test-runs/tutor-size.json) remains 7.89 GB with shared dependencies.
- Source changes, build details and recovery locations are in [DEVELOPMENT_STATE.json](DEVELOPMENT_STATE.json).

## Exact next step

Run unseen questions across three subjects with distractors that share vocabulary. Check whether quiz options admit multiple answers and whether retrieved pages support the response. Record measured latency, irrelevant retrievals and false positives. Verify focus behavior with voluntary foreground-window testing. Keep external reporting off until a recipient and delivery arrangement are explicitly authorized.
