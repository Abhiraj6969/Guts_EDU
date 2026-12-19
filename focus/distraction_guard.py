"""Transparent active-window distraction guard with 3-warning escalation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

try:
    import pygetwindow as gw
    HAS_GW = True
except Exception:
    HAS_GW = False


DEFAULT_DISTRACTION_KEYWORDS = (
    "instagram",
    "reels",
    "youtube",
    "shorts",
    "tiktok",
    "netflix",
    "prime video",
    "hotstar",
    "jiocinema",
    "twitch",
    "spotify",
    "reddit",
    "valorant",
    "bgmi",
    "steam",
    "discord",
    "facebook",
)

PROTECTED_KEYWORDS = (
    "guts edu",
    "task manager",
    "explorer",
    "settings",
    "powershell",
    "cmd",
)


@dataclass
class DistractionCheckResult:
    is_distracted: bool
    window_title: str
    warning_count: int
    action_taken: str  # 'none' | 'warning_1' | 'warning_2' | 'warning_3' | 'closed_or_minimized'


class DistractionGuard:
    """Checks active window title, issues 3 warnings, and optionally closes/minimizes in Strict Mode."""

    def __init__(
        self,
        strict_mode: bool = False,
        keywords: tuple[str, ...] = DEFAULT_DISTRACTION_KEYWORDS,
        active_title_provider: Callable[[], str] | None = None,
    ) -> None:
        self.strict_mode = strict_mode
        self.keywords = keywords
        self.warning_count = 0
        self.total_warnings = 0
        self._last_title = ""
        self._active_title_provider = active_title_provider or self._get_active_window_title

    def _get_active_window_title(self) -> str:
        if not HAS_GW:
            return ""
        try:
            win = gw.getActiveWindow()
            return (win.title or "").strip() if win else ""
        except Exception:
            return ""

    def is_distracting_title(self, title: str) -> bool:
        low = title.lower()
        if not low or any(p in low for p in PROTECTED_KEYWORDS):
            return False
        if any(k in low for k in self.keywords):
            return True
        if any(b in low for b in ("chrome", "edge", "brave", "firefox", "opera", "vlc", "media player")):
            try:
                from app.providers.nvidia import classify_distraction
                verdict = classify_distraction(title)
                if verdict is not None:
                    return verdict
            except Exception:
                pass
        return False

    def check_once(self) -> DistractionCheckResult:
        title = self._active_title_provider()
        if title != self._last_title:
            self.warning_count = 0
            self._last_title = title
        if not self.is_distracting_title(title):
            return DistractionCheckResult(False, title, 0, "none")
        if self.warning_count < 3:
            self.warning_count += 1
            self.total_warnings += 1
            return DistractionCheckResult(True, title, self.warning_count, f"warning_{self.warning_count}")
        if self.strict_mode and self._minimize_window(title):
            self.warning_count = 0
            return DistractionCheckResult(True, title, 3, "minimized")
        return DistractionCheckResult(False, title, 3, "none")

    def _minimize_window(self, title: str) -> bool:
        if not HAS_GW:
            return False
        try:
            window = gw.getActiveWindow()
            if window and window.title.strip() == title:
                window.minimize()
                return True
        except Exception:
            pass
        return False

    def minimize_all_except_guts(self) -> int:
        """Minimize all visible non-protected windows so only GUTS EDU remains maximized."""
        if not HAS_GW:
            return 0
        minimized = 0
        try:
            for win in gw.getAllWindows():
                title = (getattr(win, "title", "") or "").strip()
                low = title.lower()
                if not low or any(p in low for p in PROTECTED_KEYWORDS):
                    continue
                if getattr(win, "isMinimized", False):
                    continue
                try:
                    win.minimize()
                    minimized += 1
                except Exception:
                    pass
        except Exception:
            pass
        return minimized
