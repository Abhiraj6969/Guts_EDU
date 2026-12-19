"""Decode only notebook string fields, including unfinished JSON strings."""

import json
import re
from contextvars import ContextVar
from html import escape
from app.verification.education import unnumber

live_notes = ContextVar("live_notes", default=None)
study_plan = ContextVar("study_plan", default=None)


def notify(stage, payload=None):
    if callback := live_notes.get():
        callback(stage, payload)


LABELS = {
    "title": "# ",
    "roadmap": "- ",
    "line": "## ",
    "heading": "### ",
    "example": "**Example**  ",
    "mistake": "**Watch for**  ",
    "explanation": "",
    "check": "**Practice**  ",
    "objective": "**Goal**  ",
    "prerequisites": "**Before you start**  ",
    "worked_example": "### Worked example\n",
    "solution_steps": "- ",
    "example_result": "**Result**  ",
    "common_mistake": "**Watch for**  ",
}


class NotebookStream:
    def __init__(self):
        self.field = None
        self.key = None
        self.quoted = False
        self.escaped = False
        self.string = ""
        self.items = []

    def feed(self, chunk):
        for char in chunk:
            if self.quoted:
                if char == '"' and not self.escaped:
                    self.quoted = False
                    value = self.decode()
                    if self.field in LABELS and value.strip():
                        self.items.append(self.display(value))
                    if self.field is None:
                        self.key = value
                else:
                    self.string += char
                    self.escaped = char == "\\" and not self.escaped
            elif char == '"':
                self.string = ""
                self.quoted = True
            elif char == ":":
                self.field = self.key
            elif char in "{}]" or (char == "," and self.field not in ("roadmap", "solution_steps", "flow")):
                self.field = self.key = None

    def decode(self):
        try:
            return json.loads('"' + self.string + '"')
        except ValueError:
            # An escape sequence can span several provider tokens.
            return ""

    def display(self, value):
        if self.field in ("roadmap", "solution_steps"):
            value = unnumber(value)
        return LABELS[self.field] + value

    def markdown(self):
        parts = self.items.copy()
        if self.quoted and self.field in LABELS and (value := self.decode()):
            parts.append(self.display(value))
        return "\n\n".join(parts)


def safe_markdown(text):
    # Keep model-generated HTML and remote resources out of QTextDocument.
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\$([^$\n]+)\$", r"\1", text)
    text = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1)/(\2)", text)
    text = re.sub(r"\^(\d+)", lambda m: m[1].translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")), text)
    return escape(text, quote=False).replace("![", "\\![")
