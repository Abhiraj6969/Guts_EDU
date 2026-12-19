"""A replaceable presentation island. No educational work runs in QML."""

from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtWidgets import QComboBox, QLabel


class Governor:
    def __init__(self):
        self.ema = 0
        self.slow = self.quiet = 0
        self.eco = False

    def sample(self, delay, busy):
        self.ema = 0.25 * delay + 0.75 * self.ema
        self.slow = self.slow + 1 if self.ema > 25 or busy else 0
        self.quiet = self.quiet + 1 if self.ema < 8 and not busy else 0
        if self.slow >= 4:
            self.eco = True
        if self.quiet >= 20:
            self.eco = False
        return 0 if self.eco else 1


def attach(w, path=None):
    from PySide6.QtWidgets import QApplication

    w.quality = QComboBox()
    w.quality.addItems(["Balanced", "Auto", "Eco", "Cinematic"])
    w.quality.setAccessibleName("Graphics quality")
    try:
        if QApplication.platformName() == "offscreen":
            raise RuntimeError("Use static preview")
        from PySide6.QtGui import QColor
        from PySide6.QtQuickWidgets import QQuickWidget

        q = QQuickWidget()
        q.setClearColor(QColor("#0d1926"))
        q.setResizeMode(QQuickWidget.SizeRootObjectToView)
        q.setSource(QUrl.fromLocalFile(str(path or Path(__file__).with_name("Core.qml"))))
        if q.status() != QQuickWidget.Ready or not q.rootObject():
            q.deleteLater()
            raise RuntimeError("QML unavailable")
        w.core = q
        q.setMinimumSize(210, 210)
        q.setAccessibleName("Interactive learning core")
        root = q.rootObject()

        def apply():
            mode = w.quality.currentText()
            root.setProperty(
                "quality", {"Cinematic": 2, "Balanced": 1, "Eco": 0, "Auto": int(not governor.eco)}[mode]
            )

        import time

        governor = Governor()
        last = time.perf_counter()
        tick = QTimer(q)
        tick.setTimerType(Qt.PreciseTimer)
        previous = time.perf_counter()

        def advance():
            nonlocal previous
            now = time.perf_counter()
            if q.isVisible() and not w.isMinimized() and root.property("moving"):
                root.setProperty("angle", (root.property("angle") + 18 * min(0.08, now - previous)) % 360)
            else:
                tick.stop()
            previous = now

        tick.timeout.connect(advance)

        def motion():
            nonlocal previous
            if root.property("moving") and not tick.isActive():
                previous = time.perf_counter()
                tick.start(17)
            elif not root.property("moving"):
                tick.stop()

        root.movingChanged.connect(motion)

        def update():
            nonlocal last
            now = time.perf_counter()
            busy = w.phase in ("Preparing", "Answering")
            governor.sample(max(0, (now - last) * 1000 - 250), busy)
            last = now
            root.setProperty("awake", w.isVisible() and not w.isMinimized() and q.isVisible())
            root.setProperty("live", w.recording)
            apply()
            motion()

        w.telemetry = QTimer(w)
        w.telemetry.timeout.connect(update)
        w.telemetry.start(250)
        w.quality.currentTextChanged.connect(apply)
    except (ImportError, RuntimeError, OSError):
        w.core = QLabel("◇   G U T S    /    STATIC")
        w.quality.setCurrentText("Eco")
        w.quality.setEnabled(False)
