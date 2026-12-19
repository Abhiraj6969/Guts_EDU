"""Interactive Mermaid & SVG whiteboard HTML generator."""

from __future__ import annotations

import html


DEFAULT_MERMAID = """flowchart TD
    A["1. Physical Layer"] --> B["2. Data Link Layer"]
    B --> C["3. Network Layer"]
    C --> D["4. Transport Layer"]
    D --> E["5. Session Layer"]
    E --> F["6. Presentation Layer"]
    F --> G["7. Application Layer"]
"""


def render_board_html(
    title: str = "GUTS EDU Interactive Whiteboard",
    mermaid_code: str = DEFAULT_MERMAID,
    highlight_node: str = "",
    caption: str = "Upload notes or ask GUTS to draw any concept here!",
) -> str:
    """Return a self-contained dark-and-gold HTML page rendering a Mermaid diagram."""
    safe_title = html.escape(title)
    safe_caption = html.escape(caption)
    safe_code = mermaid_code.replace("</script>", "")
    highlight_css = ""
    if highlight_node:
        safe_node = html.escape(highlight_node)
        highlight_css = f"""
        #{safe_node} rect, #{safe_node} circle, #{safe_node} polygon {{
            stroke: #F5B942 !important;
            stroke-width: 4px !important;
            fill: #2B2412 !important;
        }}
        """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  body {{
    margin: 0;
    padding: 18px;
    background: #0B0E14;
    color: #F3F5F9;
    font-family: 'Segoe UI', sans-serif;
  }}
  .header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid #2A3447;
    padding-bottom: 10px;
    margin-bottom: 14px;
  }}
  .title {{
    color: #F5B942;
    font-size: 18px;
    font-weight: 700;
  }}
  .caption {{
    background: #19202D;
    border: 1px solid #2A3447;
    border-left: 4px solid #F5B942;
    padding: 10px 14px;
    border-radius: 8px;
    margin-bottom: 16px;
    font-size: 13px;
    color: #DCE2EE;
  }}
  .board {{
    background: #131822;
    border: 1px solid #2A3447;
    border-radius: 12px;
    padding: 16px;
    min-height: 340px;
    display: flex;
    justify-content: center;
    align-items: center;
  }}
  {highlight_css}
</style>
<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
</head>
<body>
  <div class="header">
    <div class="title">{safe_title}</div>
  </div>
  <div class="caption">{safe_caption}</div>
  <div class="board">
    <pre class="mermaid">
{safe_code}
    </pre>
  </div>
  <script>
    if (window.mermaid) {{
      mermaid.initialize({{ startOnLoad: true, theme: 'dark' }});
    }}
  </script>
</body>
</html>
"""


def lesson_board(topic: str = "", passage: str = "", position: int = 0, total: int = 0) -> str:
    heading = html.escape(topic) if topic else "What are we studying today?"
    text = html.escape(passage) if passage else "Say a topic, type a question, or upload your notes to begin."
    label = f"PASSAGE {position} OF {total}" if total else ("VOICE LESSON" if topic else "STUDY ROOM")
    width = round(100 * position / total) if total else 0
    return f"""<html><meta charset="utf-8"><style>
    body {{background:#123c38;color:#f4f4db;font:18px 'Segoe UI',sans-serif;
    padding:8% 7%;background-image:radial-gradient(#28534d 1px,transparent 1px);
    background-size:20px 20px}} small {{color:#f4ca70;letter-spacing:3px;font-weight:bold}}
    h1 {{font: bold 40px Georgia,serif;line-height:1.15}} p {{line-height:1.65;white-space:pre-wrap}}
    hr {{border:0;border-top:1px solid #62877c}} .track {{height:4px;background:#37635b}}
    .fill {{height:4px;background:#e7bf67}}</style><body><small>{label}</small>
    <h1>{heading}</h1><hr><p>{text}</p><div class="track"><div class="fill" style="width:{width}%">
    </div></div></body></html>"""
