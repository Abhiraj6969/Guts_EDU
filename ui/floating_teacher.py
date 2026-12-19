"""Spacious, readable, resizable bottom-right floating AI teacher companion."""

from __future__ import annotations

import math
from PySide6.QtCore import QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QPlainTextEdit,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QProgressBar,
    QSizeGrip,
    QVBoxLayout,
    QWidget,
)

from ui.theme import PALETTE


class AvatarWaveformWidget(QWidget):
    """Animated AI teacher orb + real-time audio waveform."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedHeight(30)
        self.state = "idle"
        self.audio_level = 0.15
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(45)

    def set_state(self, state: str) -> None:
        self.state = state
        self.update()

    def set_audio_level(self, level: float) -> None:
        self.audio_level = max(0.08, min(1.0, level))

    def _tick(self) -> None:
        self._phase += 0.22
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        cx, cy = 30, h // 2
        base_r = 10
        pulse = 3.5 * math.sin(self._phase) if self.state in ("speaking", "listening") else 1.0
        r = base_r + pulse * (0.5 + self.audio_level)

        color_map = {
            "idle": QColor(PALETTE["gold_dim"]),
            "listening": QColor(PALETTE["accent_blue"]),
            "speaking": QColor(PALETTE["gold"]),
            "thinking": QColor(PALETTE["warning"]),
        }
        ring_color = color_map.get(self.state, QColor(PALETTE["gold"]))

        painter.setPen(QPen(ring_color, 2.5))
        painter.setBrush(QColor(PALETTE["bg_elevated"]))
        painter.drawEllipse(int(cx - r), int(cy - r), int(2 * r), int(2 * r))

        painter.setPen(QColor(PALETTE["text_primary"]))
        painter.drawText(cx - 5, cy + 5, "G")

        start_x = 68
        bars = 22
        bar_w = max(4, (w - start_x - 14) // (bars * 2))
        for i in range(bars):
            amp = 0.18
            if self.state == "speaking":
                amp = 0.25 + 0.7 * abs(math.sin(self._phase + i * 0.45)) * self.audio_level
            elif self.state == "listening":
                amp = 0.2 + 0.55 * abs(math.cos(self._phase * 0.8 + i * 0.35)) * self.audio_level
            elif self.state == "thinking":
                amp = 0.2 + 0.25 * abs(math.sin(self._phase * 1.4 + i * 0.6))
            bar_h = max(4, int((h - 14) * amp))
            bx = start_x + i * (bar_w * 2)
            by = (h - bar_h) // 2
            painter.fillRect(bx, by, bar_w, bar_h, ring_color)


class FloatingTeacherWindow(QWidget):
    """Spacious, draggable, resizable bottom-right companion with easy close & voice controls."""

    read_screen_requested = Signal()
    mic_toggled = Signal(bool)
    speaker_toggled = Signal(bool)
    camera_toggled = Signal(bool)
    screen_toggled = Signal(bool)
    pause_toggled = Signal(bool)
    read_aloud_requested = Signal()
    expand_requested = Signal(str)  # 'fullscreen' | 'split'
    close_app_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._drag_pos: QPoint | None = None
        self.closing_session = False
        self._mic_on = False
        self._speaker_on = True
        self._cam_on = False
        self._screen_on = True
        self._paused = False
        self._always_on_top = True

        self.setWindowFlags(
            Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        )
        self.setMinimumSize(340, 155)
        self.resize(355, 170)
        self._build_ui()
        self.cam_btn.setToolTip("Camera check-ins unavailable in local mode.")
        self.snap_bottom_right()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(6, 6, 6, 6)

        card = QFrame()
        card.setObjectName("Card")
        card.setStyleSheet(
            f"QFrame#Card {{ background-color: {PALETTE['bg_card']}; "
            f"border: 1.5px solid {PALETTE['gold']}; border-radius: 14px; }}"
        )
        layout = QVBoxLayout(card)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(2)

        # Header row: Status + Timer + Layout + Easy Close
        hdr = QHBoxLayout()
        hdr.setSpacing(6)
        self.status_lbl = QLabel("GUTS AI · Ready")
        self.status_lbl.setStyleSheet(f"color: {PALETTE['gold']}; font-weight: 700; font-size: 13px;")
        self.timer_lbl = QLabel("60:00")
        self.timer_lbl.setStyleSheet("font-weight: 700; font-size: 14px; padding: 0 6px;")

        self.pin_btn = QPushButton("Pin")
        self.pin_btn.setCheckable(True)
        self.pin_btn.setChecked(True)
        self.pin_btn.setFixedHeight(28)
        self.pin_btn.setStyleSheet("padding:2px")
        self.pin_btn.clicked.connect(self._toggle_pin)

        self.split_btn = QPushButton("Half")
        self.split_btn.setFixedHeight(28)
        self.split_btn.clicked.connect(lambda: self.expand_requested.emit("split"))

        self.full_btn = QPushButton("Board")
        self.full_btn.setObjectName("PrimaryBtn")
        self.full_btn.setFixedHeight(28)
        self.full_btn.clicked.connect(lambda: self.expand_requested.emit("fullscreen"))

        self.close_btn = QPushButton("✕")
        self.close_btn.setObjectName("DangerBtn")
        self.close_btn.setFixedSize(30, 28)
        self.close_btn.setStyleSheet("padding: 0px; font-size: 13px; font-weight: 700;")
        self.close_btn.setToolTip("Close GUTS EDU")
        self.close_btn.clicked.connect(self.close_app_requested.emit)

        hdr.addWidget(self.status_lbl)
        hdr.addStretch()
        hdr.addWidget(self.timer_lbl)
        hdr.addWidget(self.pin_btn)
        hdr.addWidget(self.split_btn)
        hdr.addWidget(self.full_btn)
        hdr.addWidget(self.close_btn)
        layout.addLayout(hdr)

        # Avatar & Waveform
        self.avatar = AvatarWaveformWidget()
        layout.addWidget(self.avatar)

        # Live subtitles (spacious, readable)
        self.subtitle_lbl = QPlainTextEdit()
        self.subtitle_lbl.setReadOnly(True)
        self.subtitle_lbl.setPlaceholderText("Spoken captions")
        self.subtitle_lbl.setFixedHeight(40)
        layout.addWidget(self.subtitle_lbl)
        self.caption_log = QPlainTextEdit()
        self.caption_log.setReadOnly(True)
        self.caption_log.setFixedHeight(68)
        self.caption_log.setPlaceholderText("Spoken transcript")
        layout.addWidget(self.caption_log)

        # Row 1: Audio & Speaking Tools
        row1 = QHBoxLayout()
        row1.setSpacing(8)
        self.mic_btn = QPushButton("Mic: OFF")
        self.spk_btn = QPushButton("Voice: ON")
        self.read_btn = QPushButton("Read Line")
        self.read_btn.setObjectName("PrimaryBtn")
        self.pause_btn = QPushButton("Pause")

        for b in [self.mic_btn, self.spk_btn, self.read_btn, self.pause_btn]:
            b.setFixedHeight(32)
            b.setStyleSheet("font-size: 12px; padding: 4px 10px;")
            row1.addWidget(b)

        # Row 2: Vision & Resize Grip
        row2 = QHBoxLayout()
        row2.setSpacing(8)
        self.cam_btn = QPushButton("Camera: OFF")
        self.scr_btn = QPushButton("Screen: ON")
        for b in [self.cam_btn, self.scr_btn]:
            b.setFixedHeight(30)
            b.setStyleSheet("font-size: 12px; padding: 4px 10px;")
            row2.addWidget(b)
        self.talk_btn = QPushButton("Hold to talk")
        self.talk_btn.setToolTip("Hold while speaking, then release to ask your question")
        row2.addWidget(self.talk_btn)
        screen_btn = QPushButton("Read screen")
        screen_btn.setToolTip("Screen reading unavailable in local mode")
        screen_btn.clicked.connect(self.read_screen_requested.emit)
        row2.addWidget(screen_btn)
        row2.addStretch()
        row2.addWidget(QSizeGrip(self))

        self.mic_btn.clicked.connect(self._on_mic)
        self.spk_btn.clicked.connect(self._on_spk)
        self.read_btn.clicked.connect(self.read_aloud_requested.emit)
        self.cam_btn.clicked.connect(self._on_cam)
        self.scr_btn.clicked.connect(self._on_scr)
        self.pause_btn.clicked.connect(self._on_pause)

        layout.addLayout(row1)
        self.input_level = QProgressBar()
        self.input_level.setRange(0, 100)
        self.input_level.setValue(0)
        self.input_level.setTextVisible(False)
        self.input_level.setAccessibleName("Microphone input level")
        self.input_level.setFixedHeight(6)
        layout.addWidget(self.input_level)
        layout.addLayout(row2)
        root.addWidget(card)

    def closeEvent(self, event):
        if self.closing_session:
            event.accept()
        else:
            event.ignore()
            QTimer.singleShot(0, self.close_app_requested.emit)

    def snap_bottom_right(self) -> None:
        screen = QApplication.primaryScreen()
        if not screen:
            return
        avail = screen.availableGeometry()
        x = avail.right() - self.width() - 18
        y = avail.bottom() - self.height() - 18
        self.move(x, y)

    def set_timer_text(self, text: str) -> None:
        self.timer_lbl.setText(text)

    def append_caption(self, text):
        self.caption_log.appendPlainText(text)
        self.caption_log.verticalScrollBar().setValue(self.caption_log.verticalScrollBar().maximum())

    def set_subtitle(self, text: str) -> None:
        self.subtitle_lbl.setPlainText(text)

    def set_ai_state(self, state: str, label: str | None = None) -> None:
        self.avatar.set_state(state)
        self.status_lbl.setText(label or f"GUTS AI · {state.capitalize()}")

    def _toggle_pin(self) -> None:
        self._always_on_top = self.pin_btn.isChecked()
        self.setWindowFlag(Qt.WindowStaysOnTopHint, self._always_on_top)
        self.show()

    def _on_mic(self) -> None:
        self.mic_toggled.emit(not self._mic_on)

    def _on_spk(self) -> None:
        self.speaker_toggled.emit(not self._speaker_on)

    def _on_cam(self) -> None:
        self._cam_on = not self._cam_on
        self.cam_btn.setText(f"Camera: {'ON' if self._cam_on else 'OFF'}")
        self.camera_toggled.emit(self._cam_on)

    def _on_scr(self) -> None:
        self._screen_on = not self._screen_on
        self.scr_btn.setText(f"Screen: {'ON' if self._screen_on else 'OFF'}")
        self.screen_toggled.emit(self._screen_on)

    def _on_pause(self) -> None:
        self._paused = not self._paused
        self.pause_btn.setText("Resume" if self._paused else "Pause")
        self.pause_toggled.emit(self._paused)

    def mousePressEvent(self, event) -> None:
        if self.isWindow() and event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event) -> None:
        if self._drag_pos is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_pos = None
