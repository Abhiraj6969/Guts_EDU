"""Notes, diagrams, and attributed image rendering for the teaching board."""
import asyncio
import html
from typing import Any
from core.tool_registry import ToolRegistry
from workspace.image_finder import EducationalImageFinder
from workspace.whiteboard import render_board_html


class BoardTools:
    def __init__(self, dashboard, save_note):
        self.dashboard = dashboard
        self.save_note = save_note
        self.tools = ToolRegistry()
        self.image_finder = EducationalImageFinder()
        self.visual_request = 0
        self.tools.register("create_notes", self._tool_create_notes)
        self.tools.register("append_notes", self._tool_append_notes)
        self.tools.register("draw_diagram", self._tool_draw_diagram)
        self.tools.register("highlight_element", self._tool_highlight_element)
        self.tools.register("find_image", self._tool_find_image)

    def _tool_create_notes(self, args: dict[str, Any]) -> str:
        md = f"# {args['title']}\n\n{args['content_md']}"
        self.dashboard.set_notes(md)
        self.save_note(args["title"], md)
        return "Notes created."

    def _tool_append_notes(self, args: dict[str, Any]) -> str:
        self.dashboard.append_note(args["content_md"])
        return "Notes appended."

    def _tool_draw_diagram(self, args: dict[str, Any]) -> str:
        html_doc = render_board_html(
            title=args.get("title", "AI Whiteboard"),
            mermaid_code=args["mermaid_code"],
        )
        self.dashboard.web_board.setHtml(html_doc)
        return "Diagram rendered."

    def _tool_highlight_element(self, args: dict[str, Any]) -> str:
        html_doc = render_board_html(
            title="AI Whiteboard — Highlighted",
            highlight_node=args["node_id"],
            caption=args.get("caption", ""),
        )
        self.dashboard.web_board.setHtml(html_doc)
        return "Element highlighted."

    def _tool_find_image(self, args: dict[str, Any]) -> str:
        imgs = self.image_finder.search_images(args["query"], max_results=3)
        if not imgs:
            return "No images found."
        self._show_cards(imgs)
        return f"Displayed {len(imgs)} educational images."

    async def show_visuals(self, query: str) -> None:
        self.visual_request += 1
        request = self.visual_request
        images = await asyncio.to_thread(self.image_finder.search_images, query)
        if request != self.visual_request:
            return
        self._show_cards(images)

    def _show_cards(self, images):
        cards = []
        for item in images:
            if item["url"].startswith("data:image/"):
                url = html.escape(item["url"], quote=True)
                title = html.escape(item["title"])
                credit = html.escape(item.get("credit", ""))
                source = item.get("source", "")
                if source.startswith("https://"):
                    credit = f'<a style="color:#accfc1" href="{html.escape(source, quote=True)}">{credit or "Source"}</a>'
                cards.append(f'<p><img style="max-width:100%" src="{url}" alt="{title}"><br>{title}<br>{credit}</p>')
        self.dashboard.image_browser.setHtml("<body style='background:#132722;color:white;font:16px sans-serif'>" +
                                            ("".join(cards) or "No visual references found. Try a more specific topic.") + "</body>")
        self.dashboard.board_tabs.setCurrentWidget(self.dashboard.image_browser)

