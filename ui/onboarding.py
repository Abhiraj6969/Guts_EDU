"""Student onboarding wizard for GUTS EDU."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from storage.learning_profile import StudentProfile


class OnboardingDialog(QDialog):
    """Interactive first-launch setup for GUTS EDU."""

    profile_confirmed = Signal(object)

    def __init__(self, profile: StudentProfile, parent=None) -> None:
        super().__init__(parent)
        self.profile = profile
        self.setWindowTitle("Welcome to GUTS EDU — Setup Your AI Teacher")
        self.setMinimumWidth(560)
        self._build_ui()
        self._update_preview()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        title = QLabel("Welcome to GUTS EDU")
        title.setObjectName("Title")
        subtitle = QLabel("See. Listen. Understand. Teach. Adapt. Configure your personal AI tutor:")
        subtitle.setObjectName("Subtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)

        form_card = QFrame()
        form_card.setObjectName("Card")
        form = QFormLayout(form_card)
        form.setSpacing(10)

        self.name_edit = QLineEdit(self.profile.name)
        self.lang_combo = QComboBox()
        self.lang_combo.addItems(["Hinglish", "English", "Hindi", "Spanish", "French"])
        self.lang_combo.setCurrentText(self.profile.language)

        self.personality_combo = QComboBox()
        self.personality_combo.addItems([
            "Friendly",
            "Funny",
            "Professional",
            "Disciplined",
            "Patient",
        ])
        self.personality_combo.setCurrentText(self.profile.personality)

        self.gender_combo = QComboBox()
        self.gender_combo.addItems(["Female", "Male", "Neutral"])
        self.gender_combo.setCurrentText(self.profile.teacher_gender)

        self.accent_combo = QComboBox()
        self.accent_combo.addItems(["Indian (Hinglish)", "Hindi", "US English", "UK English"])
        self.accent_combo.setCurrentText(self.profile.voice_accent)

        self.level_combo = QComboBox()
        self.level_combo.addItems(["School", "University", "Other"])
        self.level_combo.setCurrentText(self.profile.education_level)

        self.depth_combo = QComboBox()
        self.depth_combo.addItems(["Detailed", "Overview"])
        self.depth_combo.setCurrentText(self.profile.teaching_depth)

        self.duration_combo = QComboBox()
        self.duration_combo.addItems(["10 min", "25 min", "60 min", "120 min"])
        dur_map = {10: "10 min", 25: "25 min", 60: "60 min", 120: "120 min"}
        self.duration_combo.setCurrentText(dur_map.get(self.profile.session_duration_min, "60 min"))

        form.addRow("Your Name:", self.name_edit)
        form.addRow("Teaching Language:", self.lang_combo)
        form.addRow("AI Personality:", self.personality_combo)
        form.addRow("Teacher Gender:", self.gender_combo)
        form.addRow("Teacher Voice:", self.accent_combo)
        form.addRow("Education Level:", self.level_combo)
        form.addRow("Explanation Depth:", self.depth_combo)
        form.addRow("Study Session:", self.duration_combo)
        layout.addWidget(form_card)

        consent_card = QFrame()
        consent_card.setObjectName("Card")
        c_layout = QVBoxLayout(consent_card)
        c_title = QLabel("Transparent Privacy & Focus Controls")
        c_title.setStyleSheet("font-weight: 700; color: #F5B942;")
        c_layout.addWidget(c_title)

        self.cam_check = QCheckBox("Camera check-ins unavailable in local mode")
        self.cam_check.setChecked(False)
        self.cam_check.setEnabled(False)

        self.screen_check = QCheckBox("Check active window titles for distractions")
        self.screen_check.setChecked(self.profile.screen_share_enabled)

        self.parent_check = QCheckBox(
            "Offer to review a report for sharing at session end"
        )
        self.parent_check.setChecked(self.profile.parent_accountability)

        self.parent_email_edit = QLineEdit(self.profile.parent_email)
        self.parent_email_edit.setPlaceholderText("Optional parent email (leave blank for Demo Preview)")

        for w in [
            self.cam_check,
            self.screen_check,
            self.parent_check,
            self.parent_email_edit,
        ]:
            c_layout.addWidget(w)
        layout.addWidget(consent_card)

        self.preview_label = QLabel()
        self.preview_label.setObjectName("Card")
        self.preview_label.setWordWrap(True)
        layout.addWidget(self.preview_label)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.start_btn = QPushButton("Start Learning with GUTS")
        self.start_btn.setObjectName("PrimaryBtn")
        self.start_btn.clicked.connect(self._on_confirm)
        btn_row.addWidget(self.start_btn)
        layout.addLayout(btn_row)

        for sig in [
            self.lang_combo.currentTextChanged,
            self.personality_combo.currentTextChanged,
            self.level_combo.currentTextChanged,
            self.depth_combo.currentTextChanged,
            self.duration_combo.currentTextChanged,
        ]:
            sig.connect(lambda _: self._update_preview())
        for chk in [self.cam_check, self.screen_check, self.parent_check]:
            chk.stateChanged.connect(lambda _: self._update_preview())

    def _update_preview(self) -> None:
        cam = "Enabled" if self.cam_check.isChecked() else "Disabled"
        scr = "Enabled" if self.screen_check.isChecked() else "Disabled"
        self.preview_label.setText(
            f"<b>Preview:</b> {self.personality_combo.currentText()} · "
            f"{self.lang_combo.currentText()} · {self.level_combo.currentText()} · "
            f"{self.depth_combo.currentText()} · {self.duration_combo.currentText()}<br>"
            f"Camera: {cam} · Screen: {scr} · Focus reminders: {scr}"
        )

    def _on_confirm(self) -> None:
        dur_val = int(self.duration_combo.currentText().split()[0])
        self.profile.name = self.name_edit.text().strip() or "Student"
        self.profile.language = self.lang_combo.currentText()
        self.profile.personality = self.personality_combo.currentText()
        self.profile.teacher_gender = self.gender_combo.currentText()
        self.profile.voice_accent = self.accent_combo.currentText()
        self.profile.education_level = self.level_combo.currentText()
        self.profile.teaching_depth = self.depth_combo.currentText()
        self.profile.session_duration_min = dur_val
        self.profile.camera_enabled = self.cam_check.isChecked()
        self.profile.screen_share_enabled = self.screen_check.isChecked()
        self.profile.strict_focus_mode = False
        self.profile.parent_accountability = self.parent_check.isChecked()
        self.profile.parent_email = self.parent_email_edit.text().strip()
        self.profile.onboarding_done = True
        self.profile_confirmed.emit(self.profile)
        self.accept()
