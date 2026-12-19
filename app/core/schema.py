"""Public API response shapes used for validation and OpenAPI."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class Source(BaseModel):
    title: str
    page: int
    section: str
    body: str


class Reply(BaseModel):
    request_id: UUID
    answer: str
    sources: list[Source]


class DocumentStatus(BaseModel):
    title: str
    passages: int
    embedded: int


class Exercise(BaseModel):
    quiz_id: UUID
    question: str


class Feedback(BaseModel):
    correct: bool
    mastery: float


class LearningPlan(BaseModel):
    subject: str
    chapter: str
    objective: str
    bloom: str
    sequence: list[str]


class Progress(BaseModel):
    skill: str
    mastery: float
    lesson_plan: LearningPlan
    reminders_enabled: bool
    revision_due: datetime | None
    prerequisites: list[str]
