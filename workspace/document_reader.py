"""Document & Question Bank reader supporting PDF, Markdown, and Text files."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class ParsedMaterial:
    title: str
    material_type: str
    raw_text: str
    topics: list[str]
    questions: list[dict[str, Any]]


class DocumentReader:
    """Extracts text, topic headings, and questions from uploaded study files."""

    def parse_file(self, file_path: str | Path, title: str = "", material_type: str = "notes") -> ParsedMaterial:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        resolved_title = title.strip() or path.stem.replace("_", " ").title()
        suffix = path.suffix.lower()

        if suffix == ".pdf":
            raw_text = self._read_pdf(path)
        else:
            raw_text = path.read_text(encoding="utf-8", errors="replace")

        topics = self._extract_topics(raw_text)
        questions = self._extract_questions(raw_text)
        return ParsedMaterial(
            title=resolved_title,
            material_type=material_type,
            raw_text=raw_text,
            topics=topics,
            questions=questions,
        )

    def parse_upload(self, path, title, material_type):
        if Path(path).suffix.lower() != ".pdf":
            return self.parse_file(path, title, material_type)
        from concurrent.futures import ProcessPoolExecutor
        import multiprocessing
        with ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn")) as pool:
            return pool.submit(self.parse_file, path, title, material_type).result()

    def _read_pdf(self, path: Path) -> str:
        import fitz  # PyMuPDF

        chunks: list[str] = []
        with fitz.open(str(path)) as doc:
            for idx, page in enumerate(doc, start=1):
                text = page.get_text("text").strip()
                if text:
                    chunks.append(f"--- Page {idx} ---\n{text}")
        return "\n\n".join(chunks)

    def _extract_topics(self, text: str) -> list[str]:
        topics: list[str] = []
        for line in text.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            # Markdown headings or numbered section headers
            if stripped.startswith("#"):
                heading = stripped.lstrip("#").strip()
                if heading and heading not in topics:
                    topics.append(heading)
            elif re.match(r"^(Unit|Chapter|Module|Topic|\d+\.)\s+[A-Za-z].{2,60}$", stripped, re.IGNORECASE):
                if stripped not in topics:
                    topics.append(stripped)
            if len(topics) >= 25:
                break
        if not topics:
            topics = ["Overview & Key Concepts"]
        return topics

    def _extract_questions(self, text: str) -> list[dict[str, Any]]:
        questions: list[dict[str, Any]] = []
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        for i, line in enumerate(lines):
            if re.match(r"^(Q\d*[\).:]|\d+[\).])\s+.+", line) or line.endswith("?"):
                q_text = re.sub(r"^(Q\d*[\).:]|\d+[\).])\s+", "", line)
                ans = ""
                if i + 1 < len(lines) and re.match(r"^(Ans|Answer)[:\s]", lines[i + 1], re.IGNORECASE):
                    ans = re.sub(r"^(Ans|Answer)[:\s]+", "", lines[i + 1], flags=re.IGNORECASE)
                questions.append({"question": q_text, "answer": ans})
            if len(questions) >= 50:
                break
        return questions
