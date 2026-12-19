"""Connect the desktop controls to session actions and manage the companion layout."""
import asyncio
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox, QDialog, QFileDialog, QInputDialog


class UICoordinator:
    def __init__(self, dashboard, floating, session):
        self.dashboard = dashboard
        self.floating = floating
        self.dashboard.notebook_requested.connect(session._request_notebook)
        self.dashboard.teaching_requested.connect(session._toggle_teaching)
        self.dashboard.choose_mic.connect(session._choose_microphone)
        self.dashboard.voice_mode.connect(session._select_voice_mode)
        self.dashboard.test_mic.connect(session._test_microphone)
        self.dashboard.test_speaker.connect(session._test_speaker)
        self.dashboard.read_screen_requested.connect(session._request_screen)
        self.floating.read_screen_requested.connect(session._request_screen)
        self.dashboard.reports_requested.connect(session._open_reports)
        self.dashboard.manage_chat_requested.connect(session._manage_history)
        self.dashboard.clear_chat_requested.connect(lambda:session.bridge.spawn(session._clear_history()))
        self.dashboard.export_chat_requested.connect(session._export_history)
        self.dashboard.chat_added.connect(session.memory.remember)
        self.dashboard.send_message_requested.connect(session._on_user_message)
        self.dashboard.upload_requested.connect(session._open_upload_dialog)
        self.dashboard.settings_requested.connect(session._open_settings_dialog)
        self.dashboard.export_notes_requested.connect(session._export_notes)
        self.dashboard.depth_changed.connect(session._on_depth_changed)
        self.dashboard.understanding_signal.connect(session._on_understanding_action)
        self.dashboard.stop_voice_requested.connect(session._interrupt_teacher)
        self.dashboard.end_session_requested.connect(session._request_exit)

        self.dashboard.layout_mode_changed.connect(self._position_companion)
        self.floating.talk_btn.pressed.connect(session._start_talking)
        self.floating.talk_btn.released.connect(session._finish_talking)
        self.floating.mic_toggled.connect(session._on_mic_toggled)
        self.floating.speaker_toggled.connect(session._on_speaker_toggled)
        self.floating.camera_toggled.connect(session._on_camera_toggled)
        self.floating.screen_toggled.connect(session._on_screen_toggled)
        self.floating.pause_toggled.connect(session._on_pause_toggled)
        self.floating.read_aloud_requested.connect(lambda: session.bridge.spawn(session._teach_current_line()))
        self.floating.expand_requested.connect(self._on_expand_requested)
        self.floating.close_app_requested.connect(session._request_exit)

    def _position_companion(self, mode: str) -> None:
        if mode == "fullscreen":
            self.floating.setParent(self.dashboard)
            self.floating.setWindowFlags(Qt.Widget)
            self.floating.pin_btn.hide()
            self.dashboard.right_layout.addWidget(self.floating, 0, Qt.AlignRight)
        else:
            self.dashboard.right_layout.removeWidget(self.floating)
            self.floating.setParent(None)
            flags = Qt.Tool | Qt.FramelessWindowHint
            if self.floating._always_on_top:
                flags |= Qt.WindowStaysOnTopHint
            self.floating.setWindowFlags(flags)
            self.floating.pin_btn.show()
            self.floating.adjustSize()
            self.floating.snap_bottom_right()
        self.floating.show()

    def _on_expand_requested(self, mode: str) -> None:
        if mode == "split":
            self.dashboard.apply_layout_mode("split_right")
        else:
            self.dashboard.apply_layout_mode("fullscreen")

    async def _open(self, dialog):
        finished = asyncio.get_running_loop().create_future()
        def resolve(code):
            if not finished.done():
                finished.set_result(code)
        dialog.finished.connect(resolve)
        dialog.open()
        try:
            return await finished
        finally:
            dialog.close()

    async def history_destination(self):
        dialog = QFileDialog(self.dashboard, "Save conversation history")
        dialog.setAcceptMode(QFileDialog.AcceptSave)
        dialog.setNameFilter("Text files (*.txt)")
        dialog.setDefaultSuffix("txt")
        dialog.selectFile("GUTS conversations.txt")
        try:
            if await self._open(dialog) == QDialog.Accepted:
                return dialog.selectedFiles()[0]
        finally:
            dialog.deleteLater()

    async def select_microphone(self, names, current):
        dialog = QInputDialog(self.dashboard)
        dialog.setWindowTitle("Choose microphone")
        dialog.setLabelText("Input for this session")
        dialog.setComboBoxItems(names)
        dialog.setTextValue(names[current])
        try:
            if await self._open(dialog) == QDialog.Accepted:
                return dialog.textValue()
        finally:
            dialog.deleteLater()

    async def _message(self, icon, title, text, buttons, default):
        dialog = QMessageBox(icon, title, text, buttons, self.dashboard)
        dialog.setTextFormat(Qt.PlainText)
        dialog.setDefaultButton(default)
        try:
            return await self._open(dialog)
        finally:
            dialog.deleteLater()

    async def confirm(self, title, text):
        code = await self._message(QMessageBox.Question, title, text,
                                   QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        return code == QMessageBox.Yes

    async def inform(self, title, message):
        await self._message(QMessageBox.Information, title, message, QMessageBox.Ok, QMessageBox.Ok)
