"""Central orchestrator connecting UI, AI, Vision, Audio, Focus Guard, and Storage."""

from __future__ import annotations

import asyncio
from copy import deepcopy
import re
from education.chapter import chapter_diagram
from app.education.assessment import QuestionAwareAssessmentEngine
from app.core.concise import concise_answer, sentence_limit
from app.education.verified_lessons import SPECS
from uuid import uuid4
from time import monotonic
from app.education.practice_store import new_quiz, assess, progress_report

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QTextCursor

from audio.manager import AudioManager
from audio.microphone import MicrophoneStream
from app.cognition.study_intent import ConversationWindow, learning_goal, lesson_action
from app.cognition.lesson_plan import prepare_lesson
from app.cognition.classroom_tools import ToolResult, parse_call, section_text
from app.verification.math import calculate
from app.core.trace import notebook_progress, mark
from audio.playback import AudioPlayer
from audio.tts import SpeakingEngine
from core.ai_manager import AIManager
from core.conversation import Conversation
from core.async_bridge import AsyncBridge
from core.config import AppConfig
from app.providers.desktop import LocalTeacher
from app.retrieval.desktop import DesktopRetrieval
from app.voice.local import Recognizer, language_hint
from core.personality import build_system_prompt
from ui.board_tools import BoardTools
from education.adaptive_learning import AdaptiveLearningEngine
from education.line_by_line_tutor import LineByLineTutor
from focus.distraction_guard import DistractionGuard
from focus.session_reporter import SessionReporter, assessment_summary
from focus.timer import StudyTimer
from security.audit_log import AuditLogger
from security.permissions import PermissionManager, PermissionState
from storage.database import Database
from storage.passage_search import PassageSearch
from storage.learning_profile import LearningProfileStore, StudentProfile
from storage.memory import CompactMemoryBrain
from ui.coordinator import UICoordinator
from ui.dashboard import MainDashboard
from ui.floating_teacher import FloatingTeacherWindow
from ui.onboarding import OnboardingDialog
from ui.settings import SettingsDialog
from ui.upload_dialog import UploadMaterialDialog
from vision.manager import VisionManager
from workspace.document_reader import DocumentReader
from workspace.export_engine import ExportEngine
from workspace.whiteboard import lesson_board

# New teaching pipeline imports
from app.education.teaching_pipeline import TEACHING_PIPELINE, TeachingPipeline
from app.education.natural_teaching import Language, TeachingMode
from app.education.adaptive_learning import InterventionType


class GutsOrchestrator(QObject):
    """Coordinates all GUTS EDU subsystems."""

    speech_finished = Signal()
    session_finished = Signal()

    def __init__(self, config: AppConfig) -> None:
        super().__init__()
        self.config = config
        self.bridge = AsyncBridge(self._operation_failed)
        self.db = Database(config.db_path)
        self.passage_search = PassageSearch(self.db)
        self.review_priority = {}
        self.reviewed_lines = set()
        self.practice_quiz = None
        self.assessment = None
        self.quiz_cursor = 0
        self.store = LearningProfileStore(self.db)
        self.reporter = SessionReporter(config, self.store)
        self.memory = CompactMemoryBrain(self.db)
        self.audit = AuditLogger(self.db)
        self.profile: StudentProfile = self.store.get_profile()

        self.permissions = PermissionManager(
            PermissionState(
                microphone=False,
                camera=False,
                screen_share=False,
                strict_focus_mode=self.profile.strict_focus_mode,
                parent_accountability=self.profile.parent_accountability,
            )
        )

        self.doc_reader = DocumentReader()
        self.adaptive = AdaptiveLearningEngine(self.store)
        self.line_tutor = LineByLineTutor()
        self.exporter = ExportEngine(config.exports_dir)

        self.ai = LocalTeacher(
            config.local_model,
            nvidia_api_key=config.nvidia_api_key,
            nvidia_model=config.nvidia_model,
        )
        self.recognizer = Recognizer()
        self.preview_task = None
        self.speech_epoch = 0
        self.hybrid_search = DesktopRetrieval(self.passage_search,self.ai.provider.slot,self.ai.provider.runtime)
        self.tutor = AIManager(config, self.ai, self.passage_search, self.adaptive, self.memory,
                               retrieval=self.hybrid_search, recognizer=self.recognizer)
        self.mic = MicrophoneStream()
        self.player = AudioPlayer()
        self.tts = SpeakingEngine(
            schedule=self.bridge.spawn,
            gender=self.profile.teacher_gender,
            accent=self.profile.voice_accent,
        )
        self.resources = self.ai.provider.manager
        self.recognizer.manager = self.tts.synthesizer.manager = self.resources
        self.hybrid_search.manager = self.resources
        self.vision = VisionManager(self.bridge, self.ai, lambda: not (self.timer.on_break or self.timer.paused), self._say, self)

        # Initialize teaching pipeline
        self.teaching_pipeline = TEACHING_PIPELINE
        self._setup_teaching_pipeline_callbacks()

        self.timer = StudyTimer(planned_minutes=self.profile.session_duration_min)
        self.guard = DistractionGuard(strict_mode=False)
        self.session_id: int | None = None
        self.topics_covered: list[str] = []
        self._session_ended = False
        self.teaching = False
        self.review_prompt = ""
        self.review_finished = False
        self.notebook_id = 0
        self.import_id = 0
        self.chapter = None
        self.previous_lesson = None
        self.chapter_gif = ""
        self.pending_chapter = ""
        self.confirming_screen = False
        self.confirming_exit = False
        self.sections = []
        self.section_index = 0
        self.questions = []
        self.question_index = 0
        self.engine = Conversation(self.tutor, config, self.bridge.spawn,
                                   lambda: not self._session_ended and self.permissions.state.microphone)
        self.audio = AudioManager(self.bridge, self.engine, self.mic, self.player, self._handle_voice_phrase,
                                  lambda: self.permissions.state.microphone, self)
        self.audio_loop = None
        self.conversation = ConversationWindow()
        self.mic_test = None
        self.break_remaining = 0
        self.lesson_turn = 0
        self.generation_task = None
        self.typed_task = None
        self.typed_question = None

        self.dashboard = MainDashboard()
        self.floating = FloatingTeacherWindow()
        self.floating.cam_btn.setEnabled(False)
        self.floating.cam_btn.setToolTip('Camera check-ins unavailable in local mode')
        self.board = BoardTools(self.dashboard, lambda title, md: self.store.save_note(self.session_id, title, md))
        self.tools = self.board.tools
        self.tts.caption = self.floating.append_caption
        self.tts.on_failure = self._playback_failed
        self.ui = UICoordinator(self.dashboard, self.floating, self)
        self.speech_finished.connect(self._voice_ready)
        self.mic.on_interrupt = self._interrupt_teacher
        self.mic.suppress_capture = lambda: self.tts.speaking

        self._tick_timer = QTimer(self)
        self._tick_timer.timeout.connect(self._on_second_tick)
        self._audio_status = QTimer(self)
        self._audio_status.timeout.connect(self._sync_audio_controls)
        self._voice_error = ""

        self._guard_timer = QTimer(self)
        self._guard_timer.timeout.connect(self._on_focus_check)


    def _operation_failed(self, message):
        self.floating.set_subtitle(message)

    def _setup_teaching_pipeline_callbacks(self):
        """Setup callbacks for the teaching pipeline integration."""
        self.teaching_pipeline.register_callback('on_notes_update', self._on_teaching_notes_update)
        self.teaching_pipeline.register_callback('on_assessment', self._on_teaching_assessment)
        self.teaching_pipeline.register_callback('on_intervention', self._on_teaching_intervention)
        self.teaching_pipeline.register_callback('on_progress', self._on_teaching_progress)
        self.teaching_pipeline.register_callback('on_visual_change', self._on_teaching_visual_change)

    def _on_teaching_notes_update(self, content: str):
        """Handle notes update from teaching pipeline."""
        self.dashboard.append_note(content)

    def _on_teaching_assessment(self, question: dict):
        """Handle assessment question from teaching pipeline."""
        q_text = question.get('question', '')
        self.dashboard.append_chat("GUTS", f"Quick check: {q_text}")
        self.floating.set_subtitle(q_text)
        self.tts.speak(q_text)

    def _on_teaching_intervention(self, intervention, guidance: dict):
        """Handle teaching intervention."""
        action = guidance.get('action')
        message = guidance.get('message', '')
        if message:
            self.dashboard.append_chat("GUTS", message)
            self.floating.set_subtitle(message)
            self.tts.speak(message)
        
        if action == 'simplify_explanation':
            self.teaching_pipeline.teaching_engine.set_context(mode=TeachingMode.BEGINNER)
        elif action == 'start_practice_mode':
            self.teaching_pipeline.teaching_engine.set_context(mode=TeachingMode.QUIZ)
        elif action == 'language_changed':
            pass  # Handled elsewhere

    def _on_teaching_progress(self, report: dict):
        """Handle progress report from teaching pipeline."""
        self.dashboard.append_chat("GUTS", 
            f"Progress: {report.get('segments_completed', 0)} segments, "
            f"{report.get('questions_correct', 0)}/{report.get('questions_answered', 0)} correct")

    def _on_teaching_visual_change(self, visual: dict):
        """Handle visual change from teaching pipeline."""
        if visual.get('type') == 'text/html':
            self._set_board_html(visual['data'])
        elif visual.get('type') == 'image/svg+xml':
            # Embed SVG in board
            html = f'<img src="{visual["data"]}" width="{visual.get("width", 500)}" height="{visual.get("height", 350)}"/>'
            self._set_board_html(f'<html><body>{html}</body></html>')

    def start(self, loop: asyncio.AbstractEventLoop | None = None) -> None:
        self.bridge.loop = loop or asyncio.get_event_loop()
        if self.profile.onboarding_done:
            self._begin_session()
            return
        dialog = OnboardingDialog(self.profile)
        self.onboarding = dialog
        def configured(accepted):
            if accepted:
                self.permissions.set_screen_share(self.profile.screen_share_enabled)
                self.store.save_profile(self.profile)
                self.audit.log("onboarding", "Completed setup")
            dialog.deleteLater()
            self.onboarding = None
            self._begin_session()
        dialog.finished.connect(configured)
        dialog.open()

    def _begin_session(self):
        self.previous_lesson = None
        self.conversation = ConversationWindow()
        self.timer = StudyTimer(planned_minutes=self.profile.session_duration_min, clock=monotonic)
        self.guard.strict_mode = False
        self.session_id = self.store.create_session(self.profile.session_duration_min)
        self.tutor.reset_dialogue()
        self.dashboard.depth_combo.setCurrentText(self.profile.teaching_depth)

        # Render initial interactive board
        self._set_board_html(lesson_board())
        self._on_screen_toggled(self.permissions.state.screen_share)

        # Start audio, Live API & timers
        self.player.start()
        self._wire_live_api()
        self.delivery_timer = QTimer(self)
        self.delivery_job = None
        self.delivery_timer.timeout.connect(self._submit_pending)
        self.delivery_timer.start(15000)
        self._submit_pending()
        self._tick_timer.start(1000)
        self._guard_timer.start(5000)

        # Require a fresh choice before optional inputs each session.
        self.permissions.set_camera(False)

        # Start device-local voice capture.
        try:
            active_loop = self.bridge.loop
            self.mic.on_audio_chunk = self._on_mic_pcm
            self.mic.on_preview = self._preview_speech
            self.mic.on_speech_phrase = self._final_phrase
            self.audio_loop = active_loop
            self._audio_status.start(200)
            self._on_mic_toggled(self.permissions.state.microphone)
        except Exception as exc:
            self.bridge.report("audio_startup", exc)

        # Show both Full Board and bottom-right Floating Companion
        self.dashboard.apply_layout_mode("fullscreen")
        self.floating.show()
        greeting = f"Hi {self.profile.name}! What would you like to study today?"
        if self.profile.language in ("Hindi", "Hinglish"):
            greeting = f"Hi {self.profile.name}! Aaj kya padhen? What topic would you like to study?"
        self.dashboard.msg_input.setPlaceholderText("Say or type a topic, for example, how gravity works")
        if not self.ai.is_configured:
            self.dashboard.append_chat("GUTS", "Your tutor uses local models for speech and questions.")
        self.dashboard.append_chat("GUTS", greeting)
        self.floating.set_subtitle(greeting)
        self._voice_ready()

    def _wire_live_api(self) -> None:
        self.engine.on_audio_chunk = self._on_live_audio
        self.engine.on_text_chunk = self._on_live_transcript
        self.engine.on_user_transcript = self._live_user
        self.engine.on_interrupted = self._interrupt_teacher
        self.engine.on_status = self.dashboard.provider_label.setText

    def _select_voice_mode(self, mode):
        self._disconnect_live()
        if mode == "local" or self._session_ended:
            return
        if not self.engine.available or not self.permissions.state.microphone:
            self.dashboard.provider_label.setText("Auto · local" if mode == "auto" else "Local · offline")
            self.floating.set_subtitle("Live requires an eligible authorized account and an enabled microphone. Staying local.")
            return
        revision = self.engine.revision
        async def choose():
            consent = await self.ui.confirm("Use Gemini Live for voice?",
                "While enabled, microphone audio goes to Google for live conversation. Usage may cost money. "
                "Only continue if authorized and eligible. Turning off the mic returns to local mode.")
            if consent and self.engine.revision == revision and not self._session_ended:
                await self.engine.start(mode, self.profile.language, consent=True)
        self.bridge.spawn(choose())

    def _disconnect_live(self):
        client = self.engine.detach()
        if client:
            self.audio.clear()
            self.player.interrupt()
            self.bridge.spawn(client.stop_live())

    def _live_user(self, text):
        if self._session_ended:
            return
        self.dashboard.append_chat("You (Voice)", text)
        
        # Check if teaching pipeline is active
        if hasattr(self, 'teaching_pipeline') and self.teaching_pipeline.state.is_active:
            self.teaching_pipeline.handle_student_input(text)
            return
        
        handled = self._lesson_control(text)
        if not handled and self.review_prompt:
            question, self.review_prompt = self.review_prompt, ""
            self.bridge.spawn(self._review_answer(question, text))
            handled = True
        if handled or self._study_command(text):
            self.player.interrupt()
            self.audio.watchdog.stop()
            self.audio.live_question = None

    def _on_mic_pcm(self, pcm_bytes: bytes, level: float) -> None:
        if self._session_ended or not self.permissions.state.microphone:
            return
        self.floating.input_level.setValue(round(level * 100))
        self.floating.avatar.set_audio_level(level)
        if level >= 0.17 and not self.audio.task and not self.engine.is_live_connected:
            self.floating.set_ai_state("listening", "GUTS AI · Hearing you...")
        self.audio.pcm(pcm_bytes)

    def _playback_failed(self, message):
        self._voice_error = message
        self.floating.spk_btn.setText("Voice error")
        self.teaching = False
        if self.chapter:
            self.dashboard.teaching_btn.setText("Resume teaching")
        self.floating.set_subtitle(message)
        self._voice_ready()

    def _voice_ready(self):
        self.floating.set_ai_state("listening" if self.mic.status() in ("LISTENING", "USER_SPEAKING") else "idle")

    def _preview_speech(self, wav_bytes):
        if not self.resources.optional_allowed() or self.audio.task or (self.preview_task and not self.preview_task.done()):
            return
        self.preview_task = self.bridge.spawn(self._show_preview(wav_bytes, self.speech_epoch))

    async def _show_preview(self, wav_bytes, epoch):
        try:
            language = language_hint(self.profile.language)
            text = await asyncio.to_thread(self.recognizer.transcribe, wav_bytes, language)
            if text and epoch == self.speech_epoch and self.permissions.state.microphone and not self._session_ended:
                self.floating.set_subtitle(text)
        except RuntimeError:
            pass  # The final turn reports model and audio errors.

    def _final_phrase(self, wav_bytes):
        if self.audio.manual or not self.permissions.state.microphone:
            return
        self.speech_epoch += 1
        accepted = self.audio.phrase(wav_bytes)
        if accepted and self.generation_task and not self.generation_task.done():
            self._interrupt_teacher()

    async def _handle_voice_phrase(self, wav_bytes: bytes) -> None:
        self.floating.set_ai_state("thinking")
        try:
            stamp = self.lesson_turn
            language = language_hint(self.profile.language)
            from app.voice.local import UncertainSpeech
            vocabulary = tuple(c.skill.replace("-"," ") for c in self.assessment.spec.concepts) if self.assessment else ()
            try:
                text = await asyncio.to_thread(self.recognizer.transcribe, wav_bytes, language, vocabulary)
            except UncertainSpeech as exc:
                if not self._session_ended and stamp == self.lesson_turn and self.permissions.state.microphone:
                    message = {"Hindi":"सवाल साफ़ नहीं सुनाई दिया। कृपया दोबारा बोलें या लिखें।",
                               "Hinglish":"Sawaal clear nahi tha. Dobara boliye ya type kijiye."}
                    self._say(message.get(self.profile.language, str(exc)))
                return
            if self._session_ended or stamp != self.lesson_turn or not self.permissions.state.microphone:
                return
            if not text:
                self._voice_ready()
                return
            self.dashboard.append_chat("You (Voice)", text)
            
            # Check if teaching pipeline is active and handle input there
            if hasattr(self, 'teaching_pipeline') and self.teaching_pipeline.state.is_active:
                self.teaching_pipeline.handle_student_input(text)
                return
            
            if self.conversation.clarify_spoken_goal(text):
                self._say("Kaunsa subject seekhna hai? Please say just the topic.")
                return
            if self._lesson_control(text):
                return
            if self.review_prompt:
                question, self.review_prompt = self.review_prompt, ""
                await self._review_answer(question, text)
            elif not self._study_command(text):
                await self._handle_ai_turn(text)
        except RuntimeError as exc:
            self.dashboard.append_chat("GUTS", str(exc))
            self.floating.set_subtitle(str(exc))
            self._voice_ready()

    def _on_live_audio(self, pcm_bytes: bytes) -> None:
        if not self.audio.receive(pcm_bytes):
            return
        self.floating.set_ai_state("speaking", "GUTS AI · Live Voice")
        self.floating.avatar.set_audio_level(0.75)

    def _on_live_transcript(self, text: str) -> None:
        if self._session_ended:
            return
        self.floating.append_caption(text)
        self.dashboard.append_chat("GUTS", text)

    def _set_board_html(self, html_doc: str) -> None:
        self.dashboard.web_board.setHtml(html_doc)

    def _display_sources(self, passages):
        self.dashboard.source_view.setPlainText(passages or "No matching passage found in your uploads.")

    async def _find_in_notes(self, query):
        stamp = self.lesson_turn
        result = await asyncio.to_thread(self.passage_search.find, query)
        if stamp == self.lesson_turn and not self._session_ended:
            self._display_sources(result)
            self.dashboard.board_tabs.setCurrentWidget(self.dashboard.source_view)
            self.floating.set_subtitle("Found these passages in your notes." if result else
                                       "No matching passage. Try a term used in the document.")

    def _local_study_result(self, call):
        """Perform read-only actions locally, including for Live voice transcripts."""
        state = self.line_tutor.state
        if call.name == "section":
            return section_text(self.dashboard.notes_view.toPlainText(), call.argument)
        if call.name == "report":
            with self.db.connection() as db:
                count = db.execute("SELECT count(*) FROM session_activity WHERE session_id=? AND kind='assessment'",
                                   (self.session_id,)).fetchone()[0]
            return ToolResult(status="ready", message=(
                f"Local study report. Active study time {self.timer.elapsed_seconds} seconds. "
                f"Current lesson lines narrated in full {len(state.narrated_lines)} of {len(state.lines)}. "
                f"Assessment responses recorded this session {count}."))
        if call.name == "diagram":
            if not self.chapter or not self.chapter_gif:
                return ToolResult(status="unavailable", message="There is no diagram for this lesson yet.")
            self._interrupt_teacher()
            board = lesson_board(state.topic, state.current_line, state.current_index+1, len(state.lines))
            self._set_board_html(board.replace("</body>", f'<img alt="Lesson flow" style="max-width:100%" src="{self.chapter_gif}"></body>'))
            self.dashboard.board_tabs.setCurrentIndex(0)
            return ToolResult(status="ready", message="Lesson flow. " + " then ".join(self.chapter["flow"])[:3500])
        if call.name == "end":
            if not self.chapter:
                return ToolResult(status="unavailable", message="There is no active lesson.")
            self._interrupt_teacher()
            self.review_prompt = ""
            self.notebook_id += 1
            self.dashboard.teaching_btn.setEnabled(True)
            return ToolResult(status="ready", message="Teaching stopped. Your notes and position are available. The study timer is still running.")
        if call.name == "calculate":
            answer = calculate(call.argument)
            if answer is not None and str(answer).strip():
                return ToolResult(status="ready", message=str(answer))
        return None

    def _lesson_control(self, text):
        call = parse_call(text, lesson=bool(self.chapter), reviewing=bool(self.review_prompt))
        if call:
            if call.name in {"example", "explain"} and self.chapter and self.tutor.dialogue.answer:
                self._interrupt_teacher()
                from app.education.text_locale import language_request
                language = language_request(text.casefold()) or self.tutor.dialogue.language or self.profile.language
                instruction = ("Give another worked example with different values" if call.name == "example"
                               else "Explain that more simply with a different analogy")
                self.bridge.spawn(self._handle_ai_turn(f"{instruction} in {language}"))
                return True
            if call.name == "switch":
                return self._existing_control("Switch to " + call.argument)
            if call.name == "language":
                self.profile.language = self.tutor.dialogue.language = call.argument
                self._say({"English":"I'll use English.", "Hindi":"अब हम हिंदी में पढ़ेंगे।",
                           "Hinglish":"Ab hum Hinglish mein padhenge."}[call.argument])
                return True
            # An evaluation stays with the active rubric. Each input has one owner.
            if call.name == "evaluate":
                return self._existing_control(text)
            if call.name in ("learn", "notes"):
                self.review_prompt = ""
                self.conversation.pending = ""
                return self._study_command(call.argument)
            if call.name == "roadmap":
                return self._study_command("Prepare detailed notes on " + call.argument)
            if call.name == "evidence":
                self._interrupt_teacher()
                self.bridge.spawn(self._find_in_notes(call.argument))
                return True
            if call.name == "doubt":
                # Keep the full question for the selected conversation provider.
                return False
            if (call.name == "calculate" and not self.engine.is_live_connected
                    and re.match(r"^(?:calculate|solve) ", text, re.I)
                    and call.argument in text.replace(" ", "")):
                return False  # Local chat already runs the verified calculator.
            if result := self._local_study_result(call):
                self._say(result.message)
                return True
            canonical = {"pause":"pause teaching", "start":"start teaching", "resume":"resume teaching",
                         "example":"give me an example", "explain":"explain that more simply",
                         "quiz":"quiz me", "revision":"show my revision plan"}
            if call.name in canonical and self._existing_control(canonical[call.name]):
                return True
        return self._existing_control(text)

    def _existing_control(self, text):
        if (self.chapter or self.notebook_id) and text.casefold().strip(" .!?") in {"pause", "pause teaching", "stop speaking", "hold on"}:
            self._interrupt_teacher()
            self.floating.set_subtitle("Paused. Say resume teaching when ready.")
            return True
        if self.chapter:
            raw = text.strip(" .!?")
            switch = re.fullmatch(r"(?:change|switch|move)(?: (?:the )?(?:subject|topic|lesson))? to (.+)", raw, re.I)
            if switch and switch[1].casefold() not in ("english", "hindi", "hinglish"):
                self._interrupt_teacher()
                self.bridge.spawn(self._prepare_chapter(switch[1], auto_start=True))
                return True
            if re.fullmatch(r"(?:return|switch back|go back) to (?:the |my )?(?:previous|earlier)(?: lesson| topic)?", raw, re.I):
                self._restore_lesson()
                return True
            if self.previous_lesson and re.fullmatch(r"(?:return|switch back|go back) to (?:the |my )?(?:previous )?"
                    + re.escape(self.previous_lesson["chapter"]["title"]) + r"(?: lesson)?", raw, re.I):
                self._restore_lesson()
                return True
        if learning_goal(text):
            self.review_prompt = ""
            self.conversation.pending = ""
            return self._study_command(text)
        if self.chapter:
            action = lesson_action(text)
            if action == "resume":
                text = "resume teaching"
            elif action in ("example", "simplify"):
                self._interrupt_teacher()
                line = self.line_tutor.state.current_line
                instruction = ("Give one new worked example for" if action == "example"
                               else "Explain in simpler language with a familiar analogy")
                self.bridge.spawn(self._handle_ai_turn(f"{instruction} {line}"))
                return True
        cmd = re.sub(r"[^\w\s]", "", text.casefold()).strip()
        cmd = re.sub(r"^(?:hey )?(?:guts|jarvis)\s+|^please\s+", "", cmd).strip()
        if self.assessment and cmd in {"quiz me","quiz","practice","quiz me on this lesson","lesson quiz"}:
            self._on_understanding_action("quiz")
            return True
        match = re.fullmatch(r"(?:quiz me on|practice|start quiz on) (addition|multiplication|linear equations)",cmd)
        if match:
            self._interrupt_teacher()
            with self.db.connection() as db:
                self.practice_quiz = new_quiz(db,match[1])
            self._say(self.practice_quiz["question"])
            return True
        if self.practice_quiz and re.fullmatch(r"(?:x\s*=\s*)?[+-]?\d{1,8}[.!]?",text.strip(),re.I):
            with self.db.connection() as db:
                result = assess(db,self.practice_quiz["quiz_id"],text.strip().rstrip(".!"))
                if self.session_id is not None:
                    db.execute("INSERT OR IGNORE INTO session_activity VALUES (?,?,?,?)",(self.session_id,"quiz",str(int(result["correct"])),self.practice_quiz["quiz_id"]))
            self.practice_quiz = None
            self._say(("Correct. " if result["correct"] else "Let's try a simpler example. ")+
                      f"Current mastery estimate: {result['mastery']:.0%}.")
            return True
        if cmd in {"show my progress","show my revision plan"}:
            with self.db.connection() as db:
                rows = progress_report(db)
                lesson = assessment_summary(db,self.session_id)[1:] if self.assessment and self.session_id else []
            arithmetic = [f"{r['skill']}: {r['mastery']:.0%} estimated mastery." +
                          (f" Review on {r['revision_due']:%Y-%m-%d}." if r['revision_due'] else "") for r in rows]
            self._say(" ".join([*lesson,*arithmetic]) or "Try a practice question to start your revision plan.")
            return True
        if cmd in {"pause timer","resume timer"}:
            self._on_pause_toggled(cmd == "pause timer")
            return True
        if cmd in {"time left","how much time is left","how much time is left on my timer"}:
            minutes,seconds = divmod(self.timer.remaining_seconds,60)
            self._say(f"{minutes} minutes and {seconds} seconds left.")
            return True
        if cmd in {"turn off break reminders","turn on break reminders"}:
            self.profile.break_reminders = cmd.startswith("turn on")
            self.store.save_profile(self.profile)
            self._say("Break reminders enabled." if self.profile.break_reminders else "Break reminders disabled.")
            return True
        for prefix in ("find in my notes ", "search my notes for ", "search my notes "):
            if cmd.startswith(prefix):
                self._interrupt_teacher()
                self.bridge.spawn(self._find_in_notes(cmd[len(prefix):]))
                return True
        if cmd in {"show sources", "show my sources", "where is that from"}:
            self.dashboard.board_tabs.setCurrentWidget(self.dashboard.source_view)
            return True
        if not self.chapter:
            return False
        state = self.line_tutor.state
        if cmd in {"pause", "pause teaching", "stop speaking", "hold on"}:
            self._interrupt_teacher()
            self.floating.set_subtitle("Paused. Say resume teaching when ready.")
        elif cmd in {"resume", "resume teaching", "start teaching"}:
            if not self.teaching and self.dashboard.teaching_btn.isEnabled():
                self._toggle_teaching()
        elif cmd in {"repeat", "repeat that", "repeat the line", "simpler", "explain it more simply",
                     "explain that more simply", "simplify that", "give me an example"}:
            self._interrupt_teacher()
            i = state.current_index
            self.review_priority[i] = self.review_priority.get(i, 0) + 1
            if cmd.startswith("repeat"):
                self.bridge.spawn(self._teach_current_line(self.lesson_turn))
            else:
                self.bridge.spawn(self._handle_ai_turn(
                    f"Explain this in everyday words with one concrete example: {state.current_line}"))
        else:
            return False
        return True

    def _on_user_message(self, text: str) -> None:
        if self.typed_task and not self.typed_task.done() and text == self.typed_question:
            return
        if self._lesson_control(text):
            return
        self._interrupt_teacher()
        
        # Check if teaching pipeline is active
        if hasattr(self, 'teaching_pipeline') and self.teaching_pipeline.state.is_active:
            self.teaching_pipeline.handle_student_input(text)
            return
        
        if self.review_prompt:
            question, self.review_prompt = self.review_prompt, ""
            self.bridge.spawn(self._review_answer(question, text))
            return
        if not self._study_command(text):
            self.typed_question = text
            self.typed_task = self.bridge.spawn(self._handle_ai_turn(text))

    def _say(self, message):
        self.dashboard.append_chat("GUTS", message)
        self.floating.set_subtitle(message)
        self.floating.set_ai_state("speaking")
        self.tts.speak(message, on_done=self.speech_finished.emit)

    def _study_command(self, text):
        text = self.conversation.resolve(text)
        if text is None:
            self._say("Which subject would you like to learn?")
            return True
        goal = learning_goal(text)
        if goal:
            self.pending_chapter = ""
            self._interrupt_teacher()
            material = self.tutor.lesson_material_id if goal.uploaded else None
            if goal.uploaded and material is None:
                self._say("Please select or upload the chapter you want to study.")
                return True
            self.dashboard.append_chat("GUTS", f"Preparing notes on {goal.subject}.")
            self.bridge.spawn(self._prepare_chapter(goal.subject, material, auto_start=goal.operation == "LEARN_SUBJECT", goal=goal))
            return True
        if re.search(r"\b(read|see|explain|look at|check)\b.{0,35}\bscreen\b", text, re.I):
            self._request_screen()
            return True
        if self.line_tutor.state.has_lines and re.fullmatch(
                r"(?:yes[, ]+)?(?:next(?: line)?|continue|go on|aage)[.! ]*", text.strip(), re.I):
            self._interrupt_teacher()
            self._on_understanding_action("next_line")
            return True
        if self.pending_chapter or re.search(r"\b(chapter|module|ch\.?\s*\d+|unit\s+\d+|(?:detailed|full|make|prepare) notes)\b", text, re.I):
            request = f"{self.pending_chapter} - {text}" if self.pending_chapter else text
            self.pending_chapter = ""
            self._interrupt_teacher()
            self.bridge.spawn(self._prepare_chapter(request))
            return True
        return False

    async def _review_answer(self, question, answer):
        stamp = self.lesson_turn
        def finished():
            if not self.review_finished and stamp == self.lesson_turn and not self._session_ended:
                self._toggle_teaching()
        if self.assessment and question in self.assessment.questions:
            result = self.assessment.assess(question, answer)
            if result.classification == "INCORRECT" and not result.uncertain:
                errors = self.tutor.dialogue.misconceptions
                errors.append(result.feedback[:400])
                del errors[:-5]
            if self.session_id is not None:
                with self.db.connection() as db:
                    db.execute("INSERT INTO session_activity VALUES (?,?,?,?)",
                               (self.session_id,"assessment",result.model_dump_json(),uuid4().hex))
            self.dashboard.append_chat("GUTS",result.feedback)
            self.floating.set_subtitle(result.feedback)
            if result.uncertain:
                self.review_prompt = question
            self.tts.speak(result.feedback,on_done=None if result.uncertain else finished)
            return
        await self._handle_ai_turn(f"Ask for clarification if the answer cannot be verified. Attribute only literal evidence. Question: {question}. Student reply: {answer}", on_done=finished)

    def _request_notebook(self, topic):
        self._interrupt_teacher()
        self.review_prompt = ""
        self.import_id += 1
        self.bridge.spawn(self._prepare_chapter(topic))

    def _toggle_teaching(self):
        if self.teaching:
            self._interrupt_teacher()
            # Also pause teaching pipeline if active
            if hasattr(self, 'teaching_pipeline') and self.teaching_pipeline.state.is_active:
                self.teaching_pipeline.pause()
            return
        if not self.chapter or self._session_ended:
            return
        if self.tts.muted:
            self.floating.set_subtitle("Turn on the speaker to resume narration. Your notes are ready to read.")
            return
        self._interrupt_teacher()
        self.review_prompt = ""
        self.teaching = True
        self.dashboard.teaching_btn.setText("Pause teaching")
        
        # Check if this is an ML chapter - use new teaching pipeline
        if self.chapter and self.chapter.get("spec_id") == "introduction-to-ml":
            self._start_teaching_pipeline()
        else:
            self.bridge.spawn(self._teach_current_line(self.lesson_turn))

    def _start_teaching_pipeline(self):
        """Start the new adaptive teaching pipeline for ML content."""
        # Determine language from profile
        lang_map = {"English": "english", "Hindi": "hindi", "Hinglish": "hinglish"}
        language = lang_map.get(self.profile.language, "hinglish")
        
        # Start teaching pipeline
        self.teaching_pipeline.start_lesson(
            module_id="1",
            topic_id="introduction-to-ml",
            subtopic_id="1.1",
            language=language
        )
        
        # Resume speech if paused
        self.teaching_pipeline.resume()

    def _record_narrated_line(self, stamp):
        state = self.line_tutor.state
        if self._session_ended or stamp != self.lesson_turn or self.session_id is None or not state.has_lines:
            return
        state.narrated_lines.add(state.current_index)
        with self.db.connection() as db:
            db.execute("INSERT OR IGNORE INTO session_activity VALUES (?,?,?,?)",
                       (self.session_id, "line", state.topic, f"{state.topic}:{state.current_index}:{state.current_line}"))
            if len(state.narrated_lines) == len(state.lines):
                db.execute("INSERT OR IGNORE INTO session_activity VALUES (?,?,?,?)",
                           (self.session_id, "completed", state.topic, state.topic))

    def _after_taught_line(self, stamp):
        if self._session_ended or not self.teaching or stamp != self.lesson_turn:
            return
        state = self.line_tutor.state
        index = state.current_index
        completed = state.is_last_line
        self._record_narrated_line(stamp)
        if not completed:
            self.line_tutor.advance_line()
        if completed or (index + 1) % 4 == 0:
            self.teaching = False
            self.dashboard.teaching_btn.setText("Replay lesson" if completed else "Resume teaching")
            self.review_finished = completed
            preferred = max(0, index - 2)
            target = max(range(index + 1), key=lambda i: (
                self.review_priority.get(i, 0), i not in self.reviewed_lines, -abs(i - preferred)))
            self.review_priority.pop(target, None)
            self.reviewed_lines.add(target)
            self.review_prompt = self.chapter["notes"][target]["check"]
            if completed:
                state.current_index = 0
            self._say(f"Quick throwback. {self.review_prompt}")
        else:
            self.bridge.spawn(self._teach_current_line(self.lesson_turn))

    def _lesson_snapshot(self):
        if not self.chapter:
            return None
        return dict(chapter=self.chapter, state=self.line_tutor.state, assessment=self.assessment,
                    quiz=self.quiz_cursor, priority=dict(self.review_priority), reviewed=set(self.reviewed_lines),
                    dialog=deepcopy(self.tutor.dialogue), material=self.tutor.lesson_material_id,
                    notes=self.dashboard.notes_view.toPlainText(), sources=self.dashboard.source_view.toPlainText())

    def _restore_lesson(self):
        saved = self.previous_lesson
        if not saved:
            self._say("Which lesson do you want to return to?")
            return
        self._interrupt_teacher()
        self.notebook_id += 1
        self.pending_chapter = self.review_prompt = ""
        self.previous_lesson = self._lesson_snapshot()
        self.chapter = saved["chapter"]
        self.chapter_gif = chapter_diagram(self.chapter["flow"])
        state = self.line_tutor.state = saved["state"]
        self.assessment, self.quiz_cursor = saved["assessment"], saved["quiz"]
        self.review_priority, self.reviewed_lines = saved["priority"], saved["reviewed"]
        self.tutor.lesson_material_id = saved["material"]
        self.tutor.lesson_topic = self.chapter.get("spec_id") or state.topic
        self.tutor.reset_dialogue()
        self.tutor.dialogue = saved["dialog"]
        self.dashboard.set_notes(saved["notes"])
        self._display_sources(saved["sources"])
        self.dashboard.teaching_btn.setEnabled(True)
        self.dashboard.teaching_btn.setText("Resume teaching")
        self._set_board_html(lesson_board(state.topic, state.current_line, state.current_index+1, len(state.lines)))
        self.floating.set_subtitle(f"Back to {state.topic}, line {state.current_index+1}. Say resume teaching when ready.")

    async def _prepare_chapter(self, request, material_id=None, *, auto_start=False, goal=None):
        from app.cognition.classroom_v6 import ambiguous, CLARIFY
        if ambiguous(request):
            self.dashboard.append_chat("GUTS", CLARIFY)
            self._say(CLARIFY)
            return
        start_stamp = self.lesson_turn
        self.notebook_id += 1
        turn = self.notebook_id
        self.dashboard.teaching_btn.setEnabled(False)
        self.review_prompt = ""
        def progress(stage, outline):
            if turn != self.notebook_id or self._session_ended or start_stamp != self.lesson_turn:
                return
            if outline:
                from app.verification.education import unnumber
                self.dashboard.append_chat("GUTS", "Draft roadmap for " + request + "\n" +
                                           "\n".join(f"{i}. {unnumber(s)}" for i,s in enumerate(outline,1)))
                stage = "Preparing the current module"
            self.floating.set_subtitle(stage + "...")

        progress("Finding lesson material", None)
        token = notebook_progress.set(progress)
        try:
            reference = await asyncio.to_thread(self.passage_search.find, request, 16, material_id)
            if turn != self.notebook_id or self._session_ended:
                return
            chapter, notebook, diagram = await prepare_lesson(
                self.ai, request, reference, (goal.language if goal else "") or self.profile.language,
                goal.level if goal else "introductory", goal.depth if goal else "standard")
        except RuntimeError as exc:
            if turn == self.notebook_id and not self._session_ended:
                self.dashboard.append_chat("GUTS", str(exc))
                self.dashboard.teaching_btn.setEnabled(bool(self.chapter))
                progress("Lesson preparation failed", None)
            return
        finally:
            notebook_progress.reset(token)
        if turn != self.notebook_id or self._session_ended:
            return
        if chapter["clarification"]:
            self.pending_chapter = request
            self.dashboard.append_chat("GUTS", chapter["clarification"])
            self.dashboard.teaching_btn.setEnabled(bool(self.chapter))
            return
        self.previous_lesson = self._lesson_snapshot()
        self._display_sources(reference)
        self.chapter = chapter
        self.tutor.lesson_material_id = material_id
        self.tutor.lesson_topic = chapter.get("spec_id") or chapter["title"]
        self.tutor.reset_dialogue()
        if goal and goal.language:
            self.tutor.dialogue.language = goal.language
        if isinstance(self.ai, LocalTeacher):
            self.ai.history.clear()
        spec = next((s for s in SPECS if s.topic == chapter.get("spec_id")),None)
        if spec and chapter.get("spec_language") == "Hinglish":
            from app.education.hinglish import HINGLISH_NN, HINGLISH_AI
            spec = HINGLISH_AI if spec.topic == HINGLISH_AI.topic else HINGLISH_NN
        self.assessment = QuestionAwareAssessmentEngine(spec,f"{self.session_id}/{turn}") if spec else None
        self.quiz_cursor = 0
        self.review_priority.clear()
        self.reviewed_lines.clear()
        self.chapter_gif = diagram
        topic = chapter["title"]
        lines = [" ".join(n["line"].split()) for n in chapter["notes"]]
        self.line_tutor.load_notes_for_topic(topic, "\n".join(lines))
        self.topics_covered.append(topic)
        self.store.save_note(self.session_id, topic, notebook)
        progress("Rendering the notebook", None)
        self.dashboard.set_notes(notebook)
        mark("notebook_display")
        self.dashboard.notes_view.moveCursor(QTextCursor.Start)
        await asyncio.sleep(0)
        if self._session_ended or turn != self.notebook_id:
            return
        if not self.dashboard.notes_view.toPlainText().strip():
            self.floating.set_subtitle("I couldn't show the notes. Please retry.")
            return
        self.dashboard.teaching_btn.setEnabled(True)
        self.dashboard.teaching_btn.setText("Teaching mode")
        self._set_board_html(lesson_board(topic, lines[0], 1, len(lines)))
        message = (f"{topic} ke notes taiyaar hain." if chapter.get("spec_language") == "Hinglish"
                   else f"Your notes on {topic} are ready.")
        self.dashboard.append_chat("GUTS", message)
        self.floating.set_subtitle(message)
        if auto_start and start_stamp == self.lesson_turn and not self.tts.muted:
            def begin():
                if (turn == self.notebook_id and start_stamp == self.lesson_turn
                        and not self._session_ended and not self.tts.muted and not self.teaching):
                    self._toggle_teaching()
            self.tts.speak(message, on_done=begin)
        elif self.tts.muted:
            self.floating.set_subtitle(message + " Voice is off. Read the notes or enable voice to start.")

    def _request_screen(self):
        if self.vision.screen_busy or self._session_ended:
            return
        if not self.ai.is_configured:
            self._say("Screen reading is unavailable in local mode.")
            return
        if not self.confirming_screen:
            self.confirming_screen = True
            self.bridge.spawn(self._confirm_screen())

    async def _confirm_screen(self):
        try:
            if await self.ui.confirm("Share entire desktop once?", "GUTS will hide its windows and send "
                                     "one snapshot of all monitors to Gemini to read the visible lesson."):
                await self.vision.read_screen((self.dashboard, self.floating))
        finally:
            self.confirming_screen = False

    async def _handle_ai_turn(self, user_text: str, lesson_turn: int | None = None, on_done=None) -> None:
        self.floating.set_ai_state("thinking", "GUTS AI · Thinking...")
        try:
            turn_stamp = self.lesson_turn
            current = asyncio.current_task()
            self.generation_task = current
            spoken = []
            limit = sentence_limit(user_text)
            def narrate(sentence):
                if turn_stamp == self.lesson_turn and not self._session_ended and sentence:
                    spoken.append(sentence)
                    self.tts.speak(sentence)
            def show_partial(text):
                if turn_stamp==self.lesson_turn and not self._session_ended:
                    preview = concise_answer(text, limit, streaming=True)
                    if preview:
                        self.floating.set_subtitle(preview)
            if lesson_turn is None:
                self.ai.on_partial = show_partial
                self.ai.on_sentence = None if limit else narrate
            summary, reply = await self.engine.text(self.profile, user_text, self.line_tutor.state.current_line)
            if self._session_ended or turn_stamp != self.lesson_turn or (lesson_turn is not None and lesson_turn != self.lesson_turn):
                return
            self._display_sources(summary)
            reply, _, visual = reply.partition("[VISUAL]")
            reply = reply.strip()
            if lesson_turn is not None:
                explanation, separator, note = reply.partition("[NOTE]")
                reply = explanation.strip()
                if separator and note.strip():
                    self.dashboard.append_note(note.strip())
            self.dashboard.append_chat("GUTS", reply)
            if spoken and reply.startswith("Local model unavailable"):
                self.tts.stop_speaking()
            self.floating.set_subtitle(reply)
            self.floating.set_ai_state("speaking", "GUTS AI · Speaking")
            def completed():
                if (lesson_turn is not None and not self.tts.muted and not reply.startswith("Local model unavailable")
                        and "[Incomplete response:" not in reply):
                    self._record_narrated_line(lesson_turn)
                (on_done or self.speech_finished.emit)()
            if spoken and not reply.startswith("Local model unavailable"):
                self.tts.after_pending(completed)
            else:
                self.tts.speak(reply, on_done=completed)

            if lesson_turn is None and any(k in user_text.lower() for k in ("image search", "search for a picture")):
                await self.board.show_visuals(user_text[:100])
        except Exception as exc:
            self.bridge.report("teacher_reply", exc)
            self.floating.set_ai_state("idle", "GUTS AI · Ready")

        finally:
            if self.generation_task is asyncio.current_task():
                self.generation_task = None
                self.ai.on_sentence = None
                self.ai.on_partial = None

    def _open_upload_dialog(self) -> None:
        dlg = UploadMaterialDialog(self.dashboard)
        dlg.material_uploaded.connect(self._on_material_uploaded)
        dlg.finished.connect(dlg.deleteLater)
        dlg.open()

    def _on_material_uploaded(self, title, path, mat_type):
        self._interrupt_teacher()
        self.notebook_id += 1
        self.import_id += 1
        self.bridge.spawn(self._import_material(title, path, mat_type, self.import_id))

    async def _import_material(self, title, path, mat_type, import_id):
        try:
            parsed = await asyncio.to_thread(self.doc_reader.parse_upload, path, title, mat_type)
            if import_id != self.import_id or self._session_ended:
                return
            if not parsed.raw_text.strip():
                raise ValueError("No readable text found. For a scanned PDF, export it with OCR first.")
            material_id = self.store.add_material(
                title=parsed.title,
                file_path=path,
                material_type=parsed.material_type,
                raw_text=parsed.raw_text,
                topics=parsed.topics,
                questions=parsed.questions,
            )
            sections = []
            heading, lines = parsed.title, []
            for raw_line in parsed.raw_text.splitlines():
                line = raw_line.strip()
                if not line or line.startswith("--- Page "):
                    continue
                if line.startswith("#") or line in parsed.topics:
                    if lines:
                        sections.append((heading, lines))
                    heading, lines = line.lstrip("# ").strip(), []
                else:
                    lines.append(line)
            if lines:
                sections.append((heading, lines))
            if not sections:
                sections.append((parsed.title, [parsed.raw_text.strip()]))
            self.sections = sections
            self.questions = parsed.questions
            self.question_index = 0
            self.section_index = 0
            self.dashboard.append_chat("GUTS", f"Imported {parsed.title}. Preparing your notes.")
            self.chapter = None
            self.dashboard.set_notes(parsed.raw_text)
            await self._prepare_chapter(parsed.title, material_id)
            if not self._session_ended:
                self.bridge.spawn(self.hybrid_search.index_material(material_id))
        except Exception as exc:
            self.bridge.report("import_material", exc)
            self.dashboard.append_chat("GUTS", "Could not prepare that file. Check that it opens and contains readable text.")

    def _open_settings_dialog(self) -> None:
        dlg = SettingsDialog(self.profile, self.config, self.ai.is_configured, self.dashboard, schedule=self.bridge.spawn,report_queue=self.reporter.queue)
        dlg.settings_saved.connect(self._on_settings_saved)
        dlg.finished.connect(dlg.deleteLater)
        dlg.open()

    def _on_settings_saved(self, profile: StudentProfile) -> None:
        self.profile = profile
        self.store.save_profile(profile)
        self.guard.strict_mode = False
        self.tts.set_voice_profile(profile.teacher_gender, profile.voice_accent)
        self.dashboard.depth_combo.setCurrentText(profile.teaching_depth)

    def _on_depth_changed(self, depth: str) -> None:
        self.profile.teaching_depth = depth
        self.store.save_profile(self.profile)

    def _load_section(self) -> None:
        self.assessment = None
        self.chapter = None
        self.pending_chapter = ""
        topic, lines = self.sections[self.section_index]
        self.topics_covered.append(topic)
        self.line_tutor.load_notes_for_topic(topic, "\n".join(lines))
        self.dashboard.append_note(f"# {topic}")
        self.bridge.spawn(self._teach_current_line())

    async def _teach_current_line(self, expected_turn=None) -> None:
        if self._session_ended or (expected_turn is not None and expected_turn != self.lesson_turn):
            return
        line_text = self.line_tutor.state.current_line
        line_num = self.line_tutor.state.current_index + 1
        if not line_text:
            return
        self.lesson_turn += 1
        turn = self.lesson_turn
        state = self.line_tutor.state
        self._set_board_html(lesson_board(state.topic, line_text, line_num, len(state.lines)))
        self.dashboard.board_tabs.setCurrentIndex(0)
        if self.chapter:
            item = self.chapter["notes"][state.current_index]
            if self.chapter_gif:
                board = lesson_board(state.topic, line_text, line_num, len(state.lines))
                self._set_board_html(board.replace("</body>", f'<img alt="Animated chapter flowchart" style="max-width:100%" src="{self.chapter_gif}"></body>'))
            speech = f"{line_text} {item['explanation']}"
            self.dashboard.append_chat("GUTS", speech)
            self.floating.set_subtitle(speech)
            if self.tts.muted:
                return
            self.tts.speak(line_text)
            self.tts.speak(item["explanation"], on_done=lambda: self._after_taught_line(turn))
            return
        self.dashboard.append_note(f"{line_num}. {line_text}")
        prompt = (
            f"We are studying '{self.line_tutor.state.topic}'. "
            f"First READ Line {line_num} word-for-word: \"{line_text}\". "
            f"Then EXPLAIN it clearly in {self.profile.teaching_depth} mode. "
            "End by asking: 'Did you understand this line? Should we move to the next line/topic, or do you have any doubt?'"
        )
        await self._handle_ai_turn(prompt + " After your check-in, write [NOTE] followed by one concise takeaway for the notebook. If a picture would clarify this passage, append [VISUAL] and a short general educational image search term.", turn)

    def _on_understanding_action(self, action: str) -> None:
        if action == "quiz" and self.chapter and self.assessment:
            questions = tuple(self.assessment.questions)
            self._interrupt_teacher()
            self.review_finished = True
            self.review_prompt = questions[self.quiz_cursor % len(questions)]
            self.quiz_cursor += 1
            self.dashboard.quiz_browser.setPlainText(self.review_prompt)
            self.dashboard.board_tabs.setCurrentWidget(self.dashboard.quiz_browser)
            self._say(self.review_prompt)
            return
        if action == "next_line":
            if not self.line_tutor.state.has_lines:
                self.line_tutor.load_notes_for_topic(
                    "Current Topic",
                    self.dashboard.notes_view.toPlainText(),
                )
                self.dashboard.set_notes(self.line_tutor.format_numbered_notes())
                self.bridge.spawn(self._teach_current_line())
                return
            _, _, finished = self.line_tutor.advance_line()
            if finished:
                msg = (
                    f"We finished all lines in '{self.line_tutor.state.topic}'! "
                    "Do you have any doubt, or should we move to the next topic or take a quick quiz?"
                )
                self.dashboard.append_chat("GUTS", msg)
                self.floating.set_subtitle(msg)
                self.tts.speak(msg)
            else:
                self.bridge.spawn(self._teach_current_line())
            return

        if action == "break":
            self._start_break(120)
            return
        if action == "next_topic" and self.sections:
            if self.section_index + 1 < len(self.sections):
                self.section_index += 1
                self._load_section()
            else:
                self.dashboard.append_chat("GUTS", "This is the last topic in your material. Try a practice question when you're ready.")
            return
        if action == "quiz" and self.questions:
            question = self.questions[self.question_index % len(self.questions)]["question"]
            self.question_index += 1
            self.dashboard.quiz_browser.setPlainText(question)
            self.dashboard.board_tabs.setCurrentWidget(self.dashboard.quiz_browser)
            self.dashboard.append_chat("GUTS", question)
            self.tts.speak(question)
            return
        prompts = {
            "next_topic": "I understood this topic! Let's write notes for the next topic, then read and explain it line by line.",
            "joke_break": "Tell me a quick study joke!",
            "quiz": "Quiz me with 1 practice question on what we just studied.",
        }
        msg = prompts.get(action, "Continue")
        self.dashboard.append_chat("You", msg)
        self.bridge.spawn(self._handle_ai_turn(msg))

    def _manage_history(self):
        from ui.history import HistoryDialog
        dialog=HistoryDialog(self.memory,self.dashboard)
        dialog.finished.connect(lambda _:self.ai.history.clear())
        dialog.finished.connect(dialog.deleteLater)
        dialog.open()

    async def _clear_history(self):
        if await self.ui.confirm("Clear study conversation history?", "Delete all stored conversation turns for this desktop profile?"):
            self._interrupt_teacher()
            self.memory.clear_history()
            self.tutor.reset_dialogue()
            self.ai.history.clear()
            self.dashboard.chat_log.clear()

    def _export_history(self):
        self.bridge.spawn(self._save_history())

    async def _save_history(self):
        path = await self.ui.history_destination()
        if path:
            await asyncio.to_thread(self._write_history, path)

    def _write_history(self, path):
        with open(path, "w", encoding="utf-8") as target:
            for role, message in self.memory.history():
                target.write(f"{'You' if role == 'user' else 'GUTS'}: {message}\n\n")

    def _export_notes(self) -> None:
        self.bridge.spawn(self._save_notebook_export())

    async def _save_notebook_export(self):
        content = self.dashboard.notes_view.toPlainText()
        out = await asyncio.to_thread(self.exporter.export_markdown, "GUTS_Study_Notes",
                                      content, self.chapter_gif if self.chapter else "")
        await self.ui.inform("Notes Exported", f"Saved to {out}")

    def _interrupt_teacher(self):
        self.lesson_turn += 1
        self.speech_epoch += 1
        if self.generation_task and not self.generation_task.done():
            self.generation_task.cancel()
        self.ai.on_sentence = None
        self.teaching = False
        if self.chapter:
            self.dashboard.teaching_btn.setText("Resume teaching")
        self.tts.stop_speaking()
        self.player.interrupt()
        # Stop teaching pipeline if active
        if hasattr(self, 'teaching_pipeline') and self.teaching_pipeline.state.is_active:
            self.teaching_pipeline.stop()
        self._voice_ready()

    def _start_talking(self):
        if self.mic_test and not self.mic_test.done():
            return
        self._interrupt_teacher()
        if not self.floating._mic_on:
            self._on_mic_toggled(True)
        if not self.floating._mic_on:
            return
        self.audio.begin_manual()
        self.floating.set_subtitle("Listening. Release when you finish your question.")

    def _finish_talking(self):
        if self.mic_test and not self.mic_test.done():
            return
        if not self.audio.finish_manual() and self.floating._mic_on:
            self.floating.set_subtitle("Hold the button while you speak, then release.")

    def _test_microphone(self):
        if self.mic_test and not self.mic_test.done():
            return
        self.mic_test = self.bridge.spawn(self._capture_test())

    async def _capture_test(self):
        self._interrupt_teacher()
        restore_off = not self.floating._mic_on
        if restore_off:
            self._on_mic_toggled(True)
        if not self.floating._mic_on:
            return
        self.audio.begin_manual()
        self.floating.set_subtitle("Mic test • speak now for 4 seconds. Nothing will be saved.")
        try:
            await asyncio.sleep(4)
            clip = self.mic.finish_manual_phrase()
            self.mic.begin_manual_phrase()
            self.floating.set_subtitle("Checking your recording locally…")
            result = await asyncio.to_thread(self.recognizer.transcribe, clip, language_hint(self.profile.language)) if clip else ""
            self.floating.set_subtitle("Mic test • " + (result or "No speech detected. Try another input."))
        except RuntimeError as exc:
            self.floating.set_subtitle(str(exc))
        finally:
            self.audio.manual = False
            self.mic.finish_manual_phrase()
            if restore_off and self.floating._mic_on:
                self._on_mic_toggled(False)

    def _test_speaker(self):
        if not self.floating._speaker_on:
            self.floating.set_subtitle("Turn Voice on, then try Test teacher voice again.")
            return
        self._interrupt_teacher()
        self._voice_error = ""
        self.floating.set_subtitle("Testing teacher voice…")
        self.tts.speak("Hi, this is GUTS. Can you hear me clearly?", on_done=self.speech_finished.emit)

    def _choose_microphone(self):
        self.bridge.spawn(self._select_microphone())

    async def _select_microphone(self):
        try:
            devices = {"Windows default": None, **await asyncio.to_thread(self.mic.input_devices)}
        except Exception as exc:
            self.floating.set_subtitle(f"Could not list microphones: {exc}")
            return
        names = list(devices)
        current = next((i for i, name in enumerate(names) if devices[name] == self.mic.device), 0)
        selection = await self.ui.select_microphone(names, current)
        if selection:
            self._on_mic_toggled(False)
            self.mic.device = devices[selection]
            self._on_mic_toggled(True)

    def _sync_audio_controls(self):
        if self._session_ended:
            self._audio_status.stop()
            return
        state = self.mic.status()
        if state == "ERROR":
            self._on_mic_toggled(False)
            self.floating.set_subtitle(self.mic.last_error)
        elif state == "LISTENING" and self.audio.task:
            state = "PROCESSING"
        active = state in ("INITIALIZING", "LISTENING", "USER_SPEAKING", "PROCESSING")
        self.floating._mic_on = active
        if not active:
            self.floating.input_level.setValue(0)
        label = {"OFF":"Mic: OFF", "INITIALIZING":"Starting…", "LISTENING":"Listening",
                 "USER_SPEAKING":"Hearing you", "PROCESSING":"Processing"}.get(state, "Retry mic")
        self.floating.mic_btn.setText(label)
        self.floating.mic_btn.setToolTip(self.mic.last_error or state)
        self.floating._speaker_on = not self.tts.muted
        voice = ("Voice: OFF" if self.tts.muted else "Voice error" if self._voice_error else
                 "Narrating" if self.tts.speaking else "Voice ready")
        self.floating.spk_btn.setText(voice)

    def _on_mic_toggled(self, enabled: bool) -> None:
        if self._session_ended:
            return
        if enabled and not self.mic._running:
            self.mic.set_muted(False)
            enabled = self.mic.start(self.audio_loop)
            if not enabled:
                self.floating.set_subtitle(f"Microphone unavailable: {self.mic.last_error}")
                self.dashboard.append_chat("GUTS", f"Microphone unavailable: {self.mic.last_error}")
        self.permissions.set_microphone(enabled)
        self.mic.set_muted(not enabled)
        if not enabled:
            self.speech_epoch += 1
            self._disconnect_live()
            self.conversation.pending = ""
            if self.mic_test and not self.mic_test.done() and self.mic_test is not asyncio.current_task(loop=self.audio_loop):
                self.mic_test.cancel()
            self.audio.clear()
            self.mic.stop()
            if not self.tts.speaking:
                self._voice_ready()
        self._sync_audio_controls()

    def _on_speaker_toggled(self, enabled: bool) -> None:
        if enabled:
            self._voice_error = ""
        if not enabled and self.teaching:
            self._interrupt_teacher()
        self.player.set_muted(not enabled)
        self.tts.set_muted(not enabled)
        if not enabled:
            self._voice_ready()
        self._sync_audio_controls()

    def _on_camera_toggled(self, enabled: bool) -> None:
        self.permissions.set_camera(enabled)
        self.profile.camera_enabled = enabled
        self.store.save_profile(self.profile)
        def ready(active):
            self.floating._cam_on = active
            self.floating.cam_btn.setText("Camera: ON" if active else "Camera: OFF")
            if enabled:
                self.floating.set_subtitle("Camera check-ins enabled." if active else "Webcam unavailable.")
        self.vision.enable_camera(enabled, ready)

    def _on_screen_toggled(self, enabled: bool) -> None:
        self.permissions.set_screen_share(enabled)
        self.floating._screen_on = enabled
        self.floating.scr_btn.setText("Focus: ON" if enabled else "Focus: OFF")

    def _on_pause_toggled(self, paused: bool) -> None:
        self.timer.set_paused(paused)

    def _start_break(self, seconds: int) -> None:
        self.break_remaining = seconds
        self.timer.start_break()
        self.break_deadline = self.timer.times["study_break"] + seconds
        self.tts.stop_speaking()
        duration = f"{seconds} seconds" if seconds % 60 else f"{seconds // 60} minute(s)"
        self.dashboard.append_chat("GUTS", f"Take {duration} to stretch. Your study timer will resume afterwards.")

    def _on_second_tick(self) -> None:
        if self.timer.on_break:
            if self.timer.clock:
                from math import ceil
                self.timer.sync()
                self.break_remaining = ceil(self.break_deadline - self.timer.times["study_break"])
            elif not self.timer.paused:
                self.break_remaining -= 1
            if self.break_remaining > 0:
                minutes, seconds = divmod(self.break_remaining, 60)
                self.floating.set_timer_text(f"Break {minutes}:{seconds:02d}")
                return
            self.timer.end_break()
            self.dashboard.append_chat("GUTS", "Welcome back. Ready for the next passage?")
            return
        snap = self.timer.tick(1)
        t_str = snap.formatted_remaining()
        self.floating.set_timer_text(t_str)
        self.dashboard.set_timer_status(t_str, f"Warnings: {self.guard.warning_count}/3")
        if snap.break_due and self.profile.break_reminders:
            self._start_break(300)
            self.floating.set_subtitle("Break time! Stretch & hydrate.")
        if snap.finished:
            self._tick_timer.stop()
            self.end_session(exited_early=False)

    def _on_focus_check(self) -> None:
        if not self.permissions.state.screen_share or self.timer.paused or self.timer.on_break:
            return
        res = self.guard.check_once()
        if not res.is_distracted:
            return
        self.audit.log("distraction", res.action_taken)
        if res.action_taken == "minimized":
            self.dashboard.apply_layout_mode("fullscreen")
            msg = f"Focus Guard: Minimized '{res.window_title}' after 3 warnings. Let's get back to study!"
        else:
            msg = f"Looks like {res.window_title} is open. Want to pick up where we left off? That is reminder {res.warning_count} of 3."
        self.dashboard.append_chat("GUTS", msg)
        self.floating.set_subtitle(msg)
        self.tts.speak(msg)

    def _open_reports(self):
        from ui.session_reports import ReportsDialog
        dialog=ReportsDialog(self)
        dialog.finished.connect(dialog.deleteLater)
        dialog.open()

    async def _review_report(self,session_id,summary):
        profile=self.profile
        target={"sms":profile.parent_phone,"guardian":profile.parent_email,"student":profile.student_email}[profile.share_to]
        method="sms" if profile.share_to=="sms" else profile.email_provider
        sender=profile.smtp_user
        if not target or not self.reporter.queue.is_verified(target) or (method!="sms" and not sender):
            await self.ui.inform("Report saved locally","Choose a recipient in Settings and verify their contact details before sharing.")
            return
        if await self.ui.confirm("Share this session report?",f"{summary}\n\nSubmit this report to {target} by {method}?"):
            await asyncio.to_thread(self.reporter.queue.approve,session_id,method,sender,target,summary)
            await asyncio.to_thread(self.reporter.queue.process_one)

    def _submit_pending(self):
        if not self._session_ended and (self.delivery_job is None or self.delivery_job.done()):
            self.delivery_job=self.bridge.spawn(asyncio.to_thread(self.reporter.queue.process_one))

    def _request_exit(self):
        if self._session_ended or self.confirming_exit:
            return
        self.confirming_exit = True
        self.bridge.spawn(self._confirm_exit())

    async def _confirm_exit(self):
        try:
            message = "Want to stay for one more line, or finish here?"
            if self.profile.parent_accountability:
                message += " Your report will be saved locally. You can review it before sharing."
            self.tts.stop_speaking()
            self.tts.speak(message)
            if await self.ui.confirm("End this study session?", message):
                self.end_session(True)
        finally:
            self.confirming_exit = False

    def end_session(self, exited_early: bool = True) -> None:
        if self._session_ended:
            return
        self._session_ended = True
        self.timer.close()
        self._tick_timer.stop()
        self._audio_status.stop()
        self._guard_timer.stop()
        self.vision.close()
        self.audio.close()
        self.tts.shutdown()
        self.bridge.spawn(self._finish_session(exited_early))

    async def _finish_session(self, exited_early):
        try:
            await self.bridge.shutdown()
            await asyncio.gather(self.engine.stop_live(), self.ai.stop_live(), self.vision.wait_closed())
            summary = await asyncio.to_thread(self.reporter.finish, self.profile, self.session_id, self.timer,
                                              tuple(self.topics_covered), self.guard.total_warnings, exited_early)
            if summary and self.profile.parent_accountability:
                await self._review_report(self.session_id,summary)
        except Exception as exc:
            self.bridge.report("finish_session", exc)
            await self.ui.inform("Session summary", "Session closed. The summary could not be completed.")
        finally:
            self.dashboard._closing_cleanly = True
            self.floating.closing_session = True
            self.floating.close()
            self.dashboard.close()
            self.session_finished.emit()

