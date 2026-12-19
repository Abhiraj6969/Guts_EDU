"""Line-by-line notes-first teaching engine for GUTS EDU."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class LineLessonState:
    topic: str = ""
    lines: list[str] = field(default_factory=list)
    current_index: int = -1
    narrated_lines: set[int] = field(default_factory=set)

    @property
    def has_lines(self) -> bool:
        return len(self.lines) > 0

    @property
    def current_line(self) -> str:
        if 0 <= self.current_index < len(self.lines):
            return self.lines[self.current_index]
        return ""

    @property
    def is_last_line(self) -> bool:
        return self.has_lines and self.current_index >= len(self.lines) - 1


class LineByLineTutor:
    """Manages writing structured notes first, then reading & explaining line by line."""

    def __init__(self) -> None:
        self.state = LineLessonState()

    def load_notes_for_topic(self, topic: str, raw_notes_text: str) -> list[str]:
        """Split notes into clean, teachable numbered lines."""
        cleaned: list[str] = []
        for ln in raw_notes_text.splitlines():
            s = ln.strip().lstrip("-•*").strip()
            if not s or s.startswith("#"):
                continue
            cleaned.append(s)

        if not cleaned:
            cleaned = [
                f"{topic}: Core definition and why it matters.",
                f"{topic}: How it works step by step.",
                f"{topic}: Real-world example and key takeaway.",
            ]

        self.state = LineLessonState(topic=topic, lines=cleaned, current_index=0)
        return cleaned

    def format_numbered_notes(self) -> str:
        if not self.state.has_lines:
            return ""
        header = f"# {self.state.topic}\n"
        body = "\n".join(
            f"{'👉 ' if i == self.state.current_index else '   '}{i + 1}. {line}"
            for i, line in enumerate(self.state.lines)
        )
        return f"{header}\n{body}"

    def advance_line(self) -> tuple[int, str, bool]:
        """Move to the next line. Returns (1-based line number, line text, topic_finished)."""
        if not self.state.has_lines:
            return 0, "", True
        if self.state.current_index + 1 >= len(self.state.lines):
            return len(self.state.lines), self.state.current_line, True
        self.state.current_index += 1
        return self.state.current_index + 1, self.state.current_line, False
