"""Permission-based selected-window screen capture."""

from __future__ import annotations

import io
from typing import Optional
from PIL import Image

try:
    import mss
    import pygetwindow as gw
    HAS_CAPTURE = True
except Exception:
    HAS_CAPTURE = False


class ScreenShareService:
    """Captures a student-selected window or primary monitor as JPEG bytes."""

    def list_window_titles(self) -> list[str]:
        if not HAS_CAPTURE:
            return []
        titles: list[str] = []
        for w in gw.getAllWindows():
            t = (w.title or "").strip()
            if t and w.visible and w.width > 100 and w.height > 100:
                titles.append(t)
        return titles

    def capture_window_jpeg(self, window_title: Optional[str] = None, max_width: int = 1024) -> bytes | None:
        if not HAS_CAPTURE:
            return None
        region = None
        if window_title:
            matches = gw.getWindowsWithTitle(window_title)
            if matches:
                win = matches[0]
                if win.width > 0 and win.height > 0:
                    region = {
                        "left": max(0, win.left),
                        "top": max(0, win.top),
                        "width": win.width,
                        "height": win.height,
                    }

        with mss.mss() as sct:
            target = region if region else sct.monitors[0]
            shot = sct.grab(target)
            img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")

        if img.width > max_width:
            ratio = max_width / float(img.width)
            img = img.resize((max_width, int(img.height * ratio)), Image.Resampling.LANCZOS)

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=90)
        return buf.getvalue()
