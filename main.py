"""Application entry point for GUTS EDU."""

from __future__ import annotations

import asyncio
import sys

from PySide6.QtWidgets import QApplication
import qasync

from core.config import AppConfig
from core.orchestrator import GutsOrchestrator
from ui.theme import GLOBAL_QSS


def main(*, classic=False, check_interface=False) -> int:
    app = QApplication(sys.argv)
    if app.platformName() == "offscreen":
        from PySide6.QtGui import QFontDatabase
        from pathlib import Path
        import os
        if not QFontDatabase.families() and os.getenv("WINDIR"):
            for face in ("segoeui.ttf", "segoeuib.ttf", "seguisym.ttf", "Nirmala.ttc"):
                QFontDatabase.addApplicationFont(str(Path(os.environ["WINDIR"]) / "Fonts" / face))
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("GUTS EDU")
    app.setStyleSheet(GLOBAL_QSS)

    loop = qasync.QEventLoop(app)
    asyncio.set_event_loop(loop)

    config = AppConfig.load()
    orchestrator = GutsOrchestrator(config)
    orchestrator.session_finished.connect(app.quit)
    old_hook = sys.excepthook
    def qt_error(kind, exc, tb):
        if issubclass(kind, (KeyboardInterrupt, SystemExit)):
            old_hook(kind, exc, tb)
        else:
            orchestrator.bridge.report("qt_callback", exc)
    sys.excepthook = qt_error
    loop.set_exception_handler(orchestrator.bridge.loop_error)
    try:
        with loop:
            if classic:
                loop.call_soon(orchestrator.start, loop)
            else:
                from ui.classroom_v6 import Classroom
                orchestrator.bridge.loop = loop
                orchestrator.classroom = Classroom(orchestrator)
                orchestrator.classroom.show()
                if check_interface:
                    from PySide6.QtCore import QTimer
                    def capture():
                        window = orchestrator.classroom
                        ok = (window.create.isVisible() and not window.banner.art.isNull()
                              and window.grab().save("interface-check.png"))
                        app.exit(0 if ok else 1)
                    QTimer.singleShot(650, capture)
            return loop.run_forever()
    finally:
        sys.excepthook = old_hook


if __name__ == "__main__":
    from multiprocessing import freeze_support
    freeze_support()
    if "--check-interface" in sys.argv:
        import os
        import tempfile
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            os.environ["GUTS_DATA_DIR"] = folder
            os.environ["QT_QPA_PLATFORM"] = "offscreen"
            sys.exit(main(check_interface=True))
    sys.exit(main())
