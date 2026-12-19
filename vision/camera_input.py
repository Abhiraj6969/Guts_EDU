"""Optional webcam input using DirectShow (CAP_DSHOW) with strict privacy safeguards."""

from __future__ import annotations

import io
import sys
from PIL import Image

try:
    import cv2
    HAS_CV2 = True
except Exception:
    HAS_CV2 = False


class CameraService:
    """Disabled by default; scans indices with DirectShow on Windows and shuts down instantly."""

    def __init__(self) -> None:
        self._cap = None
        self._active = False
        self._device_index: int | None = None

    @property
    def is_active(self) -> bool:
        return self._active

    def start(self, device_index: int | None = None) -> bool:
        if not HAS_CV2:
            return False
        if self._active:
            return True

        indices = [device_index] if device_index is not None else [0, 1, 2, 3]
        backend = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY

        for idx in indices:
            cap = cv2.VideoCapture(idx, backend)
            if cap and cap.isOpened():
                ok, frame = cap.read()
                if ok and frame is not None:
                    self._cap = cap
                    self._active = True
                    self._device_index = idx
                    return True
            if cap:
                cap.release()
        return False

    def stop(self) -> None:
        self._active = False
        self._device_index = None
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
            self._cap = None

    def capture_frame_jpeg(self, max_width: int = 640) -> bytes | None:
        if not self._active or self._cap is None:
            return None
        ok, frame = self._cap.read()
        if not ok or frame is None:
            return None
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(rgb)
        if img.width > max_width:
            ratio = max_width / float(img.width)
            img = img.resize((max_width, int(img.height * ratio)), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=70)
        return buf.getvalue()
