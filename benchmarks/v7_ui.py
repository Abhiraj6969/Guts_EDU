"""Short isolated Windows desktop measurement, no student data or microphone."""

import asyncio
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import psutil
from PySide6.QtCore import Qt

import main
from ui.classroom_v6 import Classroom


def measure(label):
    folder = Path("docs/test-runs/v7-" + label)
    folder.mkdir(exist_ok=False)
    show = Classroom.show
    results = []

    def launch(w):
        if label.startswith("prototype"):
            from ui.hologram import attach

            attach(w)
            w.core.setFixedSize(290, 290)
            w.stack.widget(0).widget().layout().insertWidget(1, w.core)
        w.setAttribute(Qt.WA_ShowWithoutActivating)
        show(w)
        w.tts.set_muted(True)

        async def record():
            try:
                process = psutil.Process()
                process.cpu_percent()
                psutil.cpu_percent()

                async def gpu():
                    cmd = [
                        "nvidia-smi",
                        "--query-gpu=utilization.gpu,memory.used",
                        "--format=csv,noheader,nounits",
                    ]
                    try:
                        return (
                            (
                                await asyncio.to_thread(
                                    subprocess.check_output,
                                    cmd,
                                    creationflags=subprocess.CREATE_NO_WINDOW,
                                    timeout=4,
                                )
                            )
                            .decode()
                            .strip()
                        )
                    except (OSError, subprocess.SubprocessError):
                        return None

                async def sample(name, duration):
                    gpu_read = asyncio.create_task(gpu())
                    start = prev = cpu_at = time.perf_counter()
                    row = {"name": name, "process": [], "system": [], "rss_mb": [], "gaps": [], "frames": []}
                    results.append(row)
                    quick = getattr(w, "core", None)
                    if quick and hasattr(quick, "quickWindow"):
                        q = quick.quickWindow()
                        row["api"] = str(q.rendererInterface().graphicsApi())

                        def frame():
                            row["frames"].append(time.perf_counter() - start)

                        q.afterRendering.connect(frame, Qt.DirectConnection)
                    while time.perf_counter() - start < duration:
                        await asyncio.sleep(0.02)
                        now = time.perf_counter()
                        row["gaps"].append(now - prev)
                        prev = now
                        if now - cpu_at >= 0.5:
                            cpu_at = now
                            row["process"].append(process.cpu_percent() / psutil.cpu_count())
                            row["system"].append(psutil.cpu_percent())
                            row["rss_mb"].append(process.memory_info().rss / 1048576)
                    if "api" in row:
                        q.afterRendering.disconnect(frame)
                        root = quick.rootObject()
                        row["details"] = [root.property(k) for k in ("awake", "moving", "angle", "quality")]
                        row["exposed"] = w.windowHandle().isExposed()
                    row["gpu_global_percent_mib"] = await gpu_read
                    (folder / "samples.json").write_text(json.dumps(results), encoding="utf8")

                await asyncio.sleep(0.7)
                w.grab().save(str(folder / "dashboard.png"))
                await sample("idle", 6)
                if hasattr(w, "quality"):
                    for mode in ("Balanced", "Cinematic", "Eco"):
                        w.quality.setCurrentText(mode)
                        w.core.rootObject().setProperty("demo", True)
                        await sample(mode, 6)
                        w.grab().save(str(folder / (mode + ".png")))
                    w.core.rootObject().setProperty("demo", False)
                w.showMinimized()
                await sample("minimized", 3)
            finally:
                w.close()

        asyncio.get_event_loop().create_task(record())

    with (
        tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp,
        patch.dict(os.environ, GUTS_DATA_DIR=tmp),
        patch.object(Classroom, "show", launch),
    ):
        main.main()
    assert results[-1]["name"] == "minimized"


if __name__ == "__main__":
    measure(sys.argv[1])
