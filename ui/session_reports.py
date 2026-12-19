"""Review a saved snapshot and its submission status."""

from PySide6.QtWidgets import QComboBox, QDialog, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout


class ReportsDialog(QDialog):
    def __init__(self, session):
        super().__init__(session.dashboard)
        self.session = session
        self.setWindowTitle("Study session reports")
        self.resize(560, 410)
        layout = QVBoxLayout(self)
        self.selector = QComboBox()
        self.body = QPlainTextEdit()
        self.body.setReadOnly(True)
        self.status = QLabel()
        self.share = QPushButton("Review for sharing")
        for widget in (self.selector, self.body, self.status, self.share):
            layout.addWidget(widget)
        with session.db.connection() as db:
            for row in db.execute("SELECT session_id FROM session_reports ORDER BY session_id DESC"):
                self.selector.addItem(f"Session {row[0]}", row[0])
        self.selector.currentIndexChanged.connect(self.load)
        self.share.clicked.connect(lambda: session.bridge.spawn(self.review()))
        self.load()

    def load(self):
        key = self.selector.currentData()
        with self.session.db.connection() as db:
            row = db.execute("SELECT body FROM session_reports WHERE session_id=?", (key,)).fetchone()
            states = db.execute(
                "SELECT recipient,status FROM report_outbox WHERE session_id=?", (key,)
            ).fetchall()
        self.body.setPlainText(row[0] if row else "Reports appear here when a study session ends.")
        self.status.setText(
            " · ".join(f"{target}: {status}" for target, status in states) or "Saved locally" if row else ""
        )
        self.share.setEnabled(bool(row))

    async def review(self):
        self.share.setEnabled(False)
        try:
            await self.session._review_report(self.selector.currentData(), self.body.toPlainText())
        finally:
            from shiboken6 import isValid

            if isValid(self):
                self.load()
