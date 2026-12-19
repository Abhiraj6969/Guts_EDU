"""Export notes and study summaries to Markdown or HTML."""

from __future__ import annotations

import base64
from datetime import datetime
from pathlib import Path


class ExportEngine:
    """Saves student notes and reports to the exports directory."""

    def __init__(self, exports_dir: Path) -> None:
        self.exports_dir = exports_dir
        self.exports_dir.mkdir(parents=True, exist_ok=True)

    def export_markdown(self, title: str, content_md: str, diagram: str = "") -> Path:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in title).strip("_") or "notes"
        out_path = self.exports_dir / f"{safe_name}_{stamp}.md"
        if diagram:
            image = out_path.with_suffix(".gif")
            image.write_bytes(base64.b64decode(diagram.split(",", 1)[1]))
            content_md += f"\n\n![Animated chapter flowchart]({image.name})"
        out_path.write_text(f"# {title}\n\n{content_md}", encoding="utf-8")
        return out_path
