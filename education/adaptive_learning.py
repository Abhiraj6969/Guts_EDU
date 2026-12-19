"""Adaptive learning engine for tracking mastery and pacing."""

from __future__ import annotations

from storage.learning_profile import LearningProfileStore


class AdaptiveLearningEngine:
    """Adjusts explanation difficulty and tracks topic mastery in SQLite."""

    def __init__(self, store: LearningProfileStore) -> None:
        self.store = store

    def record_answer(
        self,
        session_id: int | None,
        topic: str,
        question: str,
        student_answer: str,
        correct_answer: str,
        is_correct: bool,
    ) -> dict:
        new_mastery = self.store.record_quiz_attempt(
            session_id=session_id,
            topic=topic,
            question=question,
            student_answer=student_answer,
            correct_answer=correct_answer,
            is_correct=is_correct,
        )
        recommendation = self.recommend_next_step(new_mastery, is_correct)
        return {
            "topic": topic,
            "mastery_pct": new_mastery,
            "recommendation": recommendation,
        }

    def recommend_next_step(self, mastery_pct: float, last_correct: bool) -> str:
        if not last_correct:
            return "re_explain_simpler"
        if mastery_pct < 60.0:
            return "practice_more"
        if mastery_pct < 85.0:
            return "advance_with_recap"
        return "mastered_advance"

    def get_weak_topics(self, threshold: float = 65.0) -> list[str]:
        rows = self.store.get_all_mastery()
        return [r["topic"] for r in rows if float(r["mastery_pct"]) < threshold]
