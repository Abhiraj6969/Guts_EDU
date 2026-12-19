"""Validated educational tool registry for GUTS EDU."""

from __future__ import annotations

import uuid
from typing import Any, Callable
from pydantic import BaseModel, Field, ValidationError


class CreateNotesArgs(BaseModel):
    title: str = Field(..., min_length=1)
    content_md: str = Field(..., min_length=1)


class AppendNotesArgs(BaseModel):
    content_md: str = Field(..., min_length=1)


class DrawDiagramArgs(BaseModel):
    title: str = "Diagram"
    mermaid_code: str = Field(..., min_length=5)


class HighlightElementArgs(BaseModel):
    node_id: str = Field(..., min_length=1)
    caption: str = ""


class FindImageArgs(BaseModel):
    query: str = Field(..., min_length=2)


class PlotFunctionArgs(BaseModel):
    expression: str = Field(..., min_length=1)
    x_min: float = -10.0
    x_max: float = 10.0


class GenerateQuizArgs(BaseModel):
    topic: str = Field(..., min_length=1)
    difficulty: str = "medium"
    count: int = Field(3, ge=1, le=10)


class EvaluateAnswerArgs(BaseModel):
    topic: str
    question: str
    student_answer: str
    correct_answer: str
    is_correct: bool


class ChangePersonalityArgs(BaseModel):
    personality: str
    teaching_depth: str | None = None


TOOL_SCHEMAS: dict[str, type[BaseModel]] = {
    "create_notes": CreateNotesArgs,
    "append_notes": AppendNotesArgs,
    "draw_diagram": DrawDiagramArgs,
    "highlight_element": HighlightElementArgs,
    "find_image": FindImageArgs,
    "plot_function": PlotFunctionArgs,
    "generate_quiz": GenerateQuizArgs,
    "evaluate_answer": EvaluateAnswerArgs,
    "change_personality": ChangePersonalityArgs,
}


class ToolRegistry:
    """Validates tool arguments, deduplicates action IDs, and dispatches handlers."""

    def __init__(self) -> None:
        self._handlers: dict[str, Callable[[dict[str, Any]], Any]] = {}
        self._seen_action_ids: set[str] = set()

    def register(self, name: str, handler: Callable[[dict[str, Any]], Any]) -> None:
        self._handlers[name] = handler

    def list_tools(self) -> list[str]:
        return sorted(self._handlers.keys())

    def execute(
        self,
        name: str,
        raw_args: dict[str, Any],
        action_id: str | None = None,
    ) -> dict[str, Any]:
        aid = action_id or str(uuid.uuid4())
        if action_id and action_id in self._seen_action_ids:
            return {"ok": True, "duplicate": True, "action_id": aid}

        if name not in self._handlers:
            return {"ok": False, "error": f"Unknown tool: {name}", "action_id": aid}

        schema = TOOL_SCHEMAS.get(name)
        validated = raw_args
        if schema is not None:
            try:
                validated = schema(**raw_args).model_dump()
            except ValidationError as exc:
                return {"ok": False, "error": f"Invalid arguments: {exc}", "action_id": aid}

        if action_id:
            self._seen_action_ids.add(action_id)

        try:
            result = self._handlers[name](validated)
            return {"ok": True, "result": result, "action_id": aid}
        except Exception as exc:
            return {"ok": False, "error": str(exc), "action_id": aid}
