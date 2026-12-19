"""Inspect and correct locally stored conversation turns."""

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)


class HistoryDialog(QDialog):
    def __init__(self, memory, parent=None):
        super().__init__(parent)
        self.memory = memory
        self.setWindowTitle("Study conversation history")
        self.resize(560, 360)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.position = QSpinBox()
        self.role = QLabel()
        form.addRow("Turn", self.position)
        form.addRow("Speaker", self.role)
        layout.addLayout(form)
        self.content = QPlainTextEdit()
        layout.addWidget(self.content)
        actions = QHBoxLayout()
        save = QPushButton("Save correction")
        self.remove = QPushButton("Delete this turn")
        actions.addWidget(save)
        actions.addWidget(self.remove)
        layout.addLayout(actions)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        layout.addWidget(close)
        self.position.valueChanged.connect(self.load)
        save.clicked.connect(self.save)
        self.remove.clicked.connect(self.delete)
        self.refresh()

    def refresh(self):
        count = self.memory.turn_count()
        self.position.setRange(1, max(1, count))
        self.setWindowTitle(f"Study conversation history ({count} turns)")
        self.load()

    def load(self):
        self.original = self.memory.read_turn(self.position.value() - 1)
        self.content.setPlainText(self.original[1] if self.original else "")
        self.role.setText(self.original[0] if self.original else "No stored turns")
        self.remove.setEnabled(self.original is not None)

    def change(self, new_text):
        if self.original:
            self.memory.change_turn(self.position.value() - 1, self.original, new_text)
        self.refresh()

    def save(self):
        value = self.content.toPlainText().strip()
        if value:
            self.change(value)

    def delete(self):
        self.change(None)
