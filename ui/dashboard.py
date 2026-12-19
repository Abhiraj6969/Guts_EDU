"""Main GUTS EDU Teaching Board & Half-Screen Split Dashboard."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QPushButton,
    QSplitter,
    QTabWidget,
    QTextBrowser,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ui.theme import PALETTE

try:
    from PySide6.QtWebEngineCore import QWebEngineSettings
    from PySide6.QtWebEngineWidgets import QWebEngineView
    HAS_WEBENGINE = True
except ImportError:
    HAS_WEBENGINE = False


class MainDashboard(QMainWindow):
    """Full-screen teaching board & half-screen split workspace."""

    export_chat_requested = Signal()
    manage_chat_requested = Signal()
    reports_requested=Signal()
    clear_chat_requested = Signal()
    read_screen_requested = Signal()
    notebook_requested = Signal(str)
    teaching_requested = Signal()
    choose_mic = Signal()
    voice_mode = Signal(str)
    test_mic = Signal()
    test_speaker = Signal()
    chat_added = Signal(str, str)
    send_message_requested = Signal(str)
    upload_requested = Signal()
    settings_requested = Signal()
    export_notes_requested = Signal()
    depth_changed = Signal(str)
    layout_mode_changed = Signal(str)  # 'fullscreen' | 'split_left' | 'split_right' | 'mini'
    understanding_signal = Signal(str)  # 'next_line' | 'doubt' | 'next_topic' | 'joke_break' | 'quiz'
    stop_voice_requested = Signal()
    end_session_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._closing_cleanly = False
        self.setWindowTitle("GUTS EDU — Autonomous AI Teacher")
        self.resize(1280, 780)
        self._build_ui()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(12, 10, 12, 10)
        root.setSpacing(10)

        # Top Navigation & Controls Bar
        top_bar = QFrame()
        top_bar.setObjectName("Card")
        tb = QHBoxLayout(top_bar)
        tb.setContentsMargins(10, 6, 10, 6)

        brand = QLabel("GUTS EDU")
        brand.setStyleSheet(f"color: {PALETTE['gold']}; font-size: 18px; font-weight: 800;")
        tb.addWidget(brand)

        self.session_lbl = QLabel()
        tb.addStretch()
        self.depth_combo = QComboBox()
        self.depth_combo.addItems(["Detailed", "Overview"])
        self.depth_combo.setToolTip("Explanation depth")
        self.depth_combo.currentTextChanged.connect(self.depth_changed.emit)
        tb.addWidget(self.depth_combo)

        upload_btn = QPushButton("Upload material")
        upload_btn.setObjectName("PrimaryBtn")
        upload_btn.clicked.connect(self.upload_requested.emit)
        tb.addWidget(upload_btn)

        menu_btn = QPushButton("Session")
        menu = QMenu(menu_btn)
        for label, mode in [("Full board", "fullscreen"), ("Left half", "split_left"),
                            ("Right half", "split_right"), ("Mini companion", "mini")]:
            menu.addAction(label, lambda checked=False, m=mode: self.apply_layout_mode(m))
        menu.addSeparator()
        menu.addAction("Study session reports",self.reports_requested.emit)
        menu.addAction("Manage conversation history", self.manage_chat_requested.emit)
        menu.addAction("Clear conversation history",self.clear_chat_requested.emit)
        menu.addAction("Save conversation history", self.export_chat_requested.emit)
        menu.addAction("Read entire screen once", self.read_screen_requested.emit)
        menu.addAction("Choose microphone", self.choose_mic.emit)
        modes = menu.addMenu("Conversation provider")
        for mode in ("Local", "Auto", "Live"):
            modes.addAction(mode, lambda checked=False, value=mode: self.voice_mode.emit(value.lower()))
        self.provider_label = QLabel("Local · offline")
        self.provider_label.setToolTip("Session → Conversation provider. Typed requests and notes stay local.")
        tb.addWidget(self.provider_label)
        menu.addAction("Test microphone • record 4 seconds locally", self.test_mic.emit)
        menu.addAction("Test teacher voice", self.test_speaker.emit)
        menu.addAction("Settings", self.settings_requested.emit)
        menu.addAction("Stop voice", self.stop_voice_requested.emit)
        menu.addAction("End session", self.end_session_requested.emit)
        menu_btn.setMenu(menu)
        tb.addWidget(menu_btn)

        root.addWidget(top_bar)

        # Main Splitter: Left (Whiteboard/Images/Quiz) + Right (Live Notes + Tutor Chat)
        splitter = self.splitter = QSplitter(Qt.Horizontal)

        # LEFT: Interactive Teaching Board
        self.board_tabs = QTabWidget()
        if HAS_WEBENGINE:
            self.web_board = QWebEngineView()
            self.board_tabs.addTab(self.web_board, "Lesson board")
        else:
            self.web_board = QTextBrowser()
            self.board_tabs.addTab(self.web_board, "Lesson board")

        self.image_browser = QWebEngineView() if HAS_WEBENGINE else QTextBrowser()
        if HAS_WEBENGINE:
            settings = self.image_browser.settings()
            settings.setAttribute(QWebEngineSettings.JavascriptEnabled, False)
            settings.setAttribute(QWebEngineSettings.LocalContentCanAccessRemoteUrls, True)
        else:
            self.image_browser.setOpenExternalLinks(True)
        self.image_browser.setHtml(
            "<h3 style='color:#F5B942;'>Educational Visuals</h3>"
            "<p style='color:#9BA6B8;'>When GUTS explains a visual topic, fetched diagrams and images appear here.</p>"
        )
        self.board_tabs.addTab(self.image_browser, "Visuals")

        self.source_view = QTextBrowser()
        self.source_view.setPlainText("When GUTS uses uploaded material, its source passages appear here.")
        self.board_tabs.addTab(self.source_view, "Sources")
        self.quiz_browser = QTextBrowser()
        self.quiz_browser.setHtml(
            "<h3 style='color:#F5B942;'>Adaptive Quiz & Mastery</h3>"
            "<p style='color:#9BA6B8;'>Click 'Quiz Me' or finish a topic to test your understanding.</p>"
        )
        self.board_tabs.addTab(self.quiz_browser, "Practice")

        splitter.addWidget(self.board_tabs)

        # RIGHT: Live Simultaneous Notes + Interactive Tutor Conversation
        right_panel = QWidget()
        rp_lay = self.right_layout = QVBoxLayout(right_panel)
        rp_lay.setContentsMargins(0, 0, 0, 0)
        rp_lay.setSpacing(8)

        # Simultaneous Smart Notepad
        notes_hdr = QHBoxLayout()
        notes_title = QLabel("Lesson notes")
        notes_title.setStyleSheet(f"color: {PALETTE['gold']}; font-weight: 700;")
        export_btn = QPushButton("Export Notes")
        export_btn.clicked.connect(self.export_notes_requested.emit)
        notes_hdr.addWidget(notes_title)
        notes_hdr.addStretch()
        notes_hdr.addWidget(export_btn)
        rp_lay.addLayout(notes_hdr)

        compose = QHBoxLayout()
        self.topic_input = QLineEdit()
        self.topic_input.setPlaceholderText("Topic, chapter, or instructions for your notes")
        write = QPushButton("Write notes")
        def submit_topic():
            topic = self.topic_input.text().strip()
            if topic:
                self.notebook_requested.emit(topic)
        write.clicked.connect(submit_topic)
        self.topic_input.returnPressed.connect(submit_topic)
        compose.addWidget(self.topic_input)
        compose.addWidget(write)
        rp_lay.addLayout(compose)
        self.teaching_btn = QPushButton("Teaching mode")
        self.teaching_btn.setObjectName("PrimaryBtn")
        self.teaching_btn.setEnabled(False)
        self.teaching_btn.clicked.connect(self.teaching_requested.emit)
        rp_lay.addWidget(self.teaching_btn)
        self.notes_view = QTextEdit()
        self.notes_view.setReadOnly(False)
        self.notes_view.setPlaceholderText("GUTS will write structured notes here simultaneously while explaining...")
        rp_lay.addWidget(self.notes_view, stretch=3)

        # Tutor Chat / Live Transcript
        chat_title = QLabel("Conversation")
        chat_title.setStyleSheet(f"color: {PALETTE['gold']}; font-weight: 700;")
        rp_lay.addWidget(chat_title)

        self.chat_log = QTextBrowser()
        rp_lay.addWidget(self.chat_log, stretch=2)

        # Interactive Line-by-Line Understanding Pacing Buttons
        pace_row = QHBoxLayout()
        study_row = QHBoxLayout()
        b_next_line = QPushButton("Next line")
        b_next_line.setObjectName("PrimaryBtn")
        b_next_line.clicked.connect(lambda: self.understanding_signal.emit("next_line"))

        b_doubt = QPushButton("Ask GUTS")
        b_doubt.clicked.connect(self._focus_doubt_input)

        b_next_topic = QPushButton("Next Topic")
        b_next_topic.clicked.connect(lambda: self.understanding_signal.emit("next_topic"))

        b_joke = QPushButton("Study joke")
        b_joke.clicked.connect(lambda: self.understanding_signal.emit("joke_break"))

        b_quiz = QPushButton("Quiz Me")
        b_quiz.clicked.connect(lambda: self.understanding_signal.emit("quiz"))

        for b in [b_next_line, b_doubt, b_next_topic]:
            pace_row.addWidget(b)
        rp_lay.addLayout(pace_row)
        study_row.addWidget(b_quiz)
        study_row.addWidget(b_joke)
        break_btn = QPushButton("Take a break")
        break_btn.clicked.connect(lambda: self.understanding_signal.emit("break"))
        study_row.addWidget(break_btn)
        rp_lay.addLayout(study_row)

        # Text Input Fallback
        inp_row = QHBoxLayout()
        self.msg_input = QLineEdit()
        self.msg_input.setPlaceholderText("Ask GUTS anything or answer a question (or just speak!)...")
        self.msg_input.returnPressed.connect(self._send_text)
        send_btn = QPushButton("Send")
        send_btn.setObjectName("PrimaryBtn")
        send_btn.clicked.connect(self._send_text)
        inp_row.addWidget(self.msg_input)
        inp_row.addWidget(send_btn)
        rp_lay.addLayout(inp_row)

        splitter.addWidget(right_panel)
        splitter.setSizes([700, 560])
        root.addWidget(splitter, stretch=1)
        self.session_lbl.setObjectName("Subtitle")
        rp_lay.insertWidget(0, self.session_lbl)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if hasattr(self, "splitter"):
            self.splitter.setOrientation(Qt.Vertical if event.size().width() < 900 else Qt.Horizontal)

    def _focus_doubt_input(self) -> None:
        self.stop_voice_requested.emit()
        self.msg_input.setFocus()
        self.msg_input.setPlaceholderText("Type your doubt here and press Enter...")

    def closeEvent(self, event) -> None:
        if self._closing_cleanly:
            event.accept()
        else:
            event.ignore()
            QTimer.singleShot(0, self.end_session_requested.emit)

    def _send_text(self) -> None:
        text = self.msg_input.text().strip()
        if not text:
            return
        self.msg_input.clear()
        self.append_chat("You", text)
        self.send_message_requested.emit(text)

    def append_chat(self, sender: str, text: str) -> None:
        self.chat_added.emit("user" if sender.startswith("You") else "guts", text)
        color = PALETTE["gold"] if sender == "GUTS" else PALETTE["accent_blue"]
        safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")
        self.chat_log.append(f"<p><b style='color:{color};'>{sender}:</b> {safe}</p>")

    def append_note(self, markdown_chunk: str) -> None:
        current = self.notes_view.toPlainText()
        sep = "\n\n" if current.strip() else ""
        self.notes_view.setPlainText(current + sep + markdown_chunk)

    def set_notes(self, markdown_text: str) -> None:
        self.notes_view.setPlainText(markdown_text)

    def set_timer_status(self, timer_text: str, focus_text: str = "Focus: Clean") -> None:
        self.session_lbl.setText(f"Session: {timer_text} | {focus_text}")

    def apply_layout_mode(self, mode: str) -> None:
        screen = QApplication.primaryScreen()
        if mode == "mini":
            self.hide()
            self.layout_mode_changed.emit("mini")
            return

        self.show()
        if screen:
            avail = screen.availableGeometry()
            if mode == "split_left":
                self.showNormal()
                self.setGeometry(avail.x(), avail.y(), avail.width() // 2, avail.height())
            elif mode == "split_right":
                self.showNormal()
                self.setGeometry(
                    avail.x() + avail.width() // 2,
                    avail.y(),
                    avail.width() // 2,
                    avail.height(),
                )
            elif mode == "fullscreen":
                self.showFullScreen()
        self.layout_mode_changed.emit(mode)
