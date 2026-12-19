# Engine integration map

| Original pattern | EDU entry | Scope |
|---|---|---|
| live_voice_36.is_goodbye keeps recent fragments for eight seconds | app/cognition/study_intent.py ConversationWindow | Adapted for incomplete learning goals. One pending fragment expires, resets with the session and clears on mic off. No original wake commands. |
| play_replies suppresses stale queued audio after confirmed speech | core/orchestrator.py _live_user and _wire_live_api | Optional Live hook. Default local barge-in uses the local VAD, generation cancellation and player interruption. |
| build_system requests conversational language and brief responses | core/personality.py and app/education/hinglish.py | Adapted style and local teaching text. The local model still needs free-form language evaluation. |
| Live turn assembly and log_exchange | core/gemini_live.py and storage/memory.py | Existing EDU assembly and private store retained. No original history imported. |
| Model discovery, tool calls and slow workers | app/providers/local.py, app/cognition/reasoning.py, core/tool_registry.py | Keep bounded local routing. Full provider interchange, background cancellation and worker-wide verification remain open. |

The default desktop constructs LocalTeacher. Original architecture patterns are adapted in EDU. The original cloud engine is not installed as the default. Synthetic comparison used only two isolated reference functions with tool calls disabled. A real external comparison would transmit speech or prompts and has not been performed.


## Phase 2 ? 14 December 2026

Session voice selection flows through ui/dashboard.py, ui/coordinator.py and core/orchestrator.py to core/conversation.py. Local handles typed questions via the existing tutor. Auto and Live require SDK availability, explicit eligibility configuration, credentials, microphone permission and per-session confirmation. Local is the default. AudioManager sends bounded PCM to GeminiTeacherClient. The adapter drops stale callbacks and returns to local on failure. No remote retry of partial turns. Transcript commands can operate on the desktop lesson. The remote model does not receive a synchronized copy of the local notebook or chat.

app/cognition/lesson_plan.py uses Supervisor for the required chapter, subsequent rendering and optional diagram. It checks structure and supported numeric claims. This does not validate every fact or supervise all other desktop actions.

## Iteration 20 ? 14 December 2026

Session admission now passes through app/providers/manager.py for chat, notes, query context and index batches. Local recognition and synthesis report activity to the same manager. Desktop requests and completed Live transcripts use the local classroom action parser in app/cognition/classroom_tools.py. External function calls stay disabled. The local report action reads recorded activity and never queues delivery. Interruptions clear unfinished remote fragments. Full cross-provider memory and independent remote acceptance are open.

## Iteration 21 - 14 December 2026

Local desktop context and API retrieval use the session manager for heavy work. API speech activity and embedding work are tracked too. The Live adapter remains gated and externally untested. See ITERATION_21.md.
