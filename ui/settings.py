"""Settings dialog for GUTS EDU (Voice, Gender, Focus Guard, and Parent Email)."""

from __future__ import annotations

import asyncio

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from shiboken6 import isValid

from core.config import AppConfig
from focus.notifications import address, connect
from focus.progress_report import valid_phone
from storage.learning_profile import StudentProfile


class SettingsDialog(QDialog):
    """Allows updating teacher voice/gender, personality, depth, focus guard, and parent email SMTP."""

    settings_saved = Signal(object)

    def __init__(self, profile: StudentProfile, config: AppConfig, has_api_key: bool, parent=None, schedule=asyncio.ensure_future, report_queue=None) -> None:
        super().__init__(parent)
        self.schedule = schedule
        self.report_queue=report_queue
        self.profile = profile
        self.config = config
        self.has_api_key = has_api_key
        self.setWindowTitle("GUTS EDU — Settings, Voice & Parent Email")
        self.setMinimumWidth(520)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        tabs=QTabWidget()
        layout.addWidget(tabs)
        study=QWidget()
        study_layout=QVBoxLayout(study)
        tabs.addTab(study,'Study')
        form = QFormLayout()

        self.lang_combo = QComboBox()
        self.lang_combo.addItems(["Hinglish", "English", "Hindi", "Spanish", "French"])
        self.lang_combo.setCurrentText(self.profile.language)

        self.pers_combo = QComboBox()
        self.pers_combo.addItems(["Friendly", "Funny", "Professional", "Disciplined", "Patient"])
        self.pers_combo.setCurrentText(self.profile.personality)

        self.gender_combo = QComboBox()
        self.gender_combo.addItems(["Female", "Male", "Neutral"])
        self.gender_combo.setCurrentText(self.profile.teacher_gender)

        self.accent_combo = QComboBox()
        self.accent_combo.addItems(["Indian (Hinglish)", "Hindi", "US English", "UK English"])
        self.accent_combo.setCurrentText(self.profile.voice_accent)

        self.depth_combo = QComboBox()
        self.depth_combo.addItems(["Detailed", "Overview"])
        self.depth_combo.setCurrentText(self.profile.teaching_depth)

        self.dur_spin = QSpinBox()
        self.dur_spin.setRange(10, 240)
        self.dur_spin.setValue(self.profile.session_duration_min)
        self.dur_spin.setSuffix(" min")

        api_lbl = QLabel(
            "API key configured" if self.has_api_key else f"Local Ollama ({self.config.local_model})"
        )
        api_lbl.setStyleSheet("color: #2ECC71;" if self.has_api_key else "color: #F39C12;")

        form.addRow("Language:", self.lang_combo)
        form.addRow("Personality:", self.pers_combo)
        form.addRow("Teacher Gender:", self.gender_combo)
        form.addRow("Teacher Voice:", self.accent_combo)
        form.addRow("Depth:", self.depth_combo)
        form.addRow("Session Length:", self.dur_spin)
        form.addRow("Tutor engine:", api_lbl)
        study_layout.addLayout(form)

        self.break_chk = QCheckBox("Remind me to take study breaks")
        self.break_chk.setChecked(self.profile.break_reminders)
        study_layout.addWidget(self.break_chk)


        reports=QWidget()
        p_form=QFormLayout(reports)
        tabs.addTab(reports,"Reports")
        self.parent_chk=QCheckBox("Offer to share my report when a session ends")
        self.parent_chk.setChecked(self.profile.parent_accountability)
        p_form.addRow(self.parent_chk)
        self.student_email=QLineEdit(self.profile.student_email)
        self.parent_email=QLineEdit(self.profile.parent_email)
        self.parent_phone=QLineEdit(self.profile.parent_phone)
        p_form.addRow("Student email",self.student_email)
        p_form.addRow("Guardian email",self.parent_email)
        p_form.addRow("Guardian SMS",self.parent_phone)
        self.share_to=QComboBox()
        for label,key in [("Guardian email","guardian"),("Student email","student"),("Guardian SMS","sms")]:
            self.share_to.addItem(label,key)
        self.share_to.setCurrentIndex(max(0,self.share_to.findData(self.profile.share_to)))
        p_form.addRow("Review for sharing with",self.share_to)
        self.provider=QComboBox()
        self.provider.addItem("Gmail API","gmail")
        self.provider.addItem("Gmail SMTP","smtp")
        self.provider.setCurrentIndex(max(0,self.provider.findData(self.profile.email_provider)))
        p_form.addRow("Email service",self.provider)
        self.smtp_user=QLineEdit(self.profile.smtp_user)
        self.smtp_user.setReadOnly(True)
        p_form.addRow("Sender account",self.smtp_user)
        self.connect_btn=QPushButton("Connect sender with Google")
        self.connect_btn.clicked.connect(lambda:self.schedule(self._account_action("connect")))
        p_form.addRow(self.connect_btn)
        self.code=QLineEdit()
        self.code.setMaxLength(8)
        self.code.setPlaceholderText("Code from recipient's inbox")
        p_form.addRow("Verification code",self.code)
        self.challenge_btn=QPushButton("Send verification code to selected recipient")
        self.challenge_btn.clicked.connect(lambda:self.schedule(self._account_action("challenge")))
        p_form.addRow(self.challenge_btn)
        self.verify_btn=QPushButton("Verify code")
        self.verify_btn.clicked.connect(lambda:self.schedule(self._account_action("verify")))
        p_form.addRow(self.verify_btn)
        self.mail_status=QLabel()
        self.mail_status.setWordWrap(True)
        p_form.addRow(self.mail_status)

        btns = QHBoxLayout()
        btns.addStretch()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        save_btn = QPushButton("Save Settings")
        save_btn.setObjectName("PrimaryBtn")
        save_btn.clicked.connect(self._save)
        btns.addWidget(cancel_btn)
        btns.addWidget(save_btn)
        layout.addLayout(btns)

    async def _account_action(self,action):
        method=self.provider.currentData()
        target=self.student_email.text().strip() if self.share_to.currentData()=="student" else self.parent_email.text().strip()
        if action!="connect" and self.share_to.currentData()=="sms":
            target=self.parent_phone.text().strip()
            method="sms"
        self.connect_btn.setEnabled(False)
        self.challenge_btn.setEnabled(False)
        self.verify_btn.setEnabled(False)
        try:
            if action=="connect":
                sender=await asyncio.to_thread(connect,method)
                if isValid(self):
                    self.smtp_user.setText(sender)
                message="Sender authorized."
            elif action=="challenge":
                await asyncio.to_thread(self.report_queue.challenge,target,method,self.smtp_user.text())
                message="Verification code submitted."
            else:
                ok=self.report_queue.verify(target,self.code.text().strip())
                message="Recipient verified." if ok else "Code invalid or expired."
        except (OSError,ValueError,KeyError):
            message="Check the configured Google desktop client file and email addresses."
        except Exception:
            message="Authorization or verification failed. Check the sender account and connection."
        finally:
            if isValid(self):
                self.mail_status.setText(message)
                for button in (self.connect_btn,self.challenge_btn,self.verify_btn):
                    button.setEnabled(True)

    def _save(self) -> None:
        phone = self.parent_phone.text().strip().replace(" ", "").replace("-", "")
        if phone and not valid_phone(phone):
            box = QMessageBox(QMessageBox.Warning, "Parent SMS number", "Include + and the country code, followed by the number.", QMessageBox.Ok, self)
            box.finished.connect(box.deleteLater)
            box.open()
            return
        try:
            for field in (self.parent_email, self.student_email):
                if field.text().strip():
                    address(field.text().strip())
        except ValueError as exc:
            self.mail_status.setText(str(exc))
            return
        self.profile.parent_phone = phone
        self.profile.language = self.lang_combo.currentText()
        self.profile.personality = self.pers_combo.currentText()
        self.profile.teacher_gender = self.gender_combo.currentText()
        self.profile.voice_accent = self.accent_combo.currentText()
        self.profile.teaching_depth = self.depth_combo.currentText()
        self.profile.session_duration_min = self.dur_spin.value()
        self.profile.break_reminders = self.break_chk.isChecked()
        self.profile.strict_focus_mode = False
        self.profile.parent_accountability = self.parent_chk.isChecked()
        self.profile.parent_email = self.parent_email.text().strip()
        self.profile.student_email=self.student_email.text().strip()
        self.profile.share_to=self.share_to.currentData()
        self.profile.email_provider=self.provider.currentData()
        self.profile.smtp_user=self.smtp_user.text()
        self.settings_saved.emit(self.profile)
        self.accept()
