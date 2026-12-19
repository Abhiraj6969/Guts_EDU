"""Accessible selection and context for the current lesson's diagram."""

from html import escape

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QWidget

from app.education.visual_notes import choose


class VisualFocus(QWidget):
    def __init__(self):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.choice = QComboBox()
        self.choice.setAccessibleName("Select a diagram element")
        self.description = QLabel()
        self.description.setWordWrap(True)
        layout.addWidget(self.choice)
        layout.addWidget(self.description, 1)
        self.choice.currentIndexChanged.connect(self.describe)
        self.hide()
        self.visual = None

    def display(self, page, index):
        self.visual = choose(page)
        self.choice.blockSignals(True)
        self.choice.clear()
        self.index = index
        self.setVisible(bool(self.visual))
        if self.visual:
            v = self.visual
            self.choice.addItem("Explore diagram")
            if v.kind == "motion":
                self.choice.addItems([f"Time = {i} s" for i in range(6)])
            else:
                self.choice.addItems([f"{i + 1}   {s[:30]}" for i, s in enumerate(v.labels)])
        self.choice.blockSignals(False)
        self.describe(0)

    def describe(self, n):
        v = self.visual
        self.context = ""
        if v and n > 0:
            if v.kind == "motion":
                t = n - 1
                self.context = f"At {t} s the distance is 2 m/s × {t} s = {2 * t} m. The slope is the speed."
            elif v.caption == "Before posting a class photo":
                self.context = (
                    "Check who appears. Every identifiable person has a say.",
                    "Ask before posting. Agreeing to a photo and agreeing to publish it are separate decisions.",
                    "No permission means keep the photo private. Silence does not count as consent.",
                    "Share only with the agreed audience. A class chat and a public post have different audiences.",
                )[n - 1]
            else:
                self.context = v.caption + " — " + v.labels[n - 1]
                if v.kind == "process" and n < len(v.labels):
                    self.context += ". Next step — " + v.labels[n]
        self.description.setText("<span style='color:#7ce0ce'>" + escape(self.context) + "</span>")

    def current(self, index):
        return self.context if self.index == index else ""
