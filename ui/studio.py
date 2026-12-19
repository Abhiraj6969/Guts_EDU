"""Opt-in V7 shell. Reuses the existing form, lesson controller and session store."""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout

from ui.hologram import attach

def title(text, name):
    label = QLabel(text)
    label.setObjectName(name)
    return label


def install(w):
    from PySide6.QtWidgets import QPushButton

    from ui.visual_focus import VisualFocus

    w.focus_visual = VisualFocus()
    w.visual_choices = {}
    w.focus_visual.choice.currentIndexChanged.connect(lambda i: w.visual_choices.update({w.index: i}))
    w.slide.parentWidget().layout().insertWidget(1, w.focus_visual)
    w.review_visual = VisualFocus()
    w.notes_layout.insertWidget(1, w.review_visual)
    w.setWindowTitle("GUTS EDU   /   Studio")
    outer=w.setup_outer
    outer.removeWidget(w.fields)
    attach(w)
    head = QHBoxLayout()
    head.addSpacing(14)
    head.addWidget(title("STUDY STUDIO    /    07", "tag"))
    head.addStretch()
    w.resume_last = QPushButton("Resume lesson")
    w.resume_last.setVisible((w.folder / "resume.json").exists())
    w.resume_last.clicked.connect(w.restore_lesson)
    head.addWidget(w.resume_last)
    head.addWidget(QLabel("Graphics"))
    head.addWidget(w.quality)
    outer.insertLayout(0, head)
    body = QHBoxLayout()
    body.setSpacing(16)
    outer.addLayout(body, 1)
    rail = QFrame()
    rail.setObjectName("panel")
    rail.setFixedWidth(288)
    col = QVBoxLayout(rail)
    col.setContentsMargins(16, 24, 16, 22)
    col.addWidget(title("01    /    SESSION PLAN", "tag"))
    col.addWidget(title("Your classroom", "heading"))
    col.addStretch()
    col.addWidget(w.core)
    w.core.setFixedSize(254, 254)
    if isinstance(w.core, QLabel):
        w.core.setAlignment(Qt.AlignCenter)
        w.core.setStyleSheet("font-size:18px;color:#963e69")
    col.addStretch()
    w.signal_label = title("READY TO PLAN", "tag")
    col.addWidget(w.signal_label)
    summary = QLabel()
    summary.setWordWrap(True)
    summary.setStyleSheet("font-size:15px;color:#593651")
    col.addWidget(summary)

    def details():
        summary.setText(
            f"{w.minutes.value()} min   /   {w.mode.currentText()}\n{w.notes.currentText()} notes   /   {w.teaching.currentText()} teaching"
        )

    for selector in (w.notes, w.teaching, w.mode):
        selector.currentTextChanged.connect(details)
    w.minutes.valueChanged.connect(details)
    details()
    body.addWidget(rail)
    form = QVBoxLayout()
    form.setSpacing(9)
    w.fields.setObjectName("fields")
    w.fields.layout().setContentsMargins(16, 16, 16, 16)
    w.fields.layout().setSpacing(20)
    from app.education.visual_notes import document

    def highlight(focus, browser, n):
        if not focus.visual or focus.index >= len(w.pages):
            return
        bar = browser.verticalScrollBar()
        y = bar.value()
        browser.setHtml(document(w.pages[focus.index], w.plan.mode, slide=browser is w.slide, focus=n))
        bar.setValue(y)

    w.review_visual.choice.currentIndexChanged.connect(lambda n: highlight(w.review_visual, w.book, n))
    w.focus_visual.choice.currentIndexChanged.connect(lambda n: highlight(w.focus_visual, w.slide, n))
    form.addWidget(w.fields, 1)
    body.addLayout(form, 1)
    w.begin.setAccessibleName("Begin teaching")
    w.book.setAccessibleName("Smart notebook")
    w.slide.setAccessibleName("Teaching slide")

    def resize_panel():
        rail.setVisible(w.width() >= 1280 and w.height() >= 650)

    w.stack.currentChanged.connect(resize_panel)
    w.studio_rail = rail
    resize_panel()
    w.studio_status = QTimer(w)

    def activity():
        if not w.isVisible() or w.isMinimized():
            return
        w.signal_label.setText("LISTENING" if w.recording else "READY TO PLAN")
        if hasattr(w.core, "rootObject"):
            node = w.core.rootObject()
            level = getattr(w, "mic_level", 0) if w.recording else 0
            old = node.property("amplitude")
            if abs(old - level) > 0.005:
                node.setProperty("amplitude", old + (level - old) * (0.7 if level > old else 0.25))
        interval = 50 if w.recording else 250
        if interval != w.studio_status.interval():
            w.studio_status.setInterval(interval)

    w.studio_status.timeout.connect(activity)
    w.studio_status.start(250)
