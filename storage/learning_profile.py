"""Student profile, uploaded materials, and mastery persistence."""

from __future__ import annotations

from contextlib import nullcontext
import json
from dataclasses import dataclass, fields
from typing import Any

from storage.database import Database


@dataclass
class StudentProfile:
    name: str = "Student"
    language: str = "Hinglish"
    personality: str = "Friendly"
    teacher_gender: str = "Female"
    voice_accent: str = "Indian (Hinglish)"
    education_level: str = "University"
    teaching_depth: str = "Detailed"
    session_duration_min: int = 60
    camera_enabled: bool = False
    screen_share_enabled: bool = False
    strict_focus_mode: bool = False
    parent_accountability: bool = False
    parent_email: str = ""
    parent_phone: str = ""
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    share_to: str = "guardian"
    student_email: str = ""
    email_provider: str = "gmail"
    onboarding_done: bool = False
    break_reminders: bool = True
    institution: str = ""


class LearningProfileStore:
    """High-level repository for student preferences, materials, and mastery."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def get_profile(self) -> StudentProfile:
        with self.db.connection() as conn:
            columns = ", ".join(field.name for field in fields(StudentProfile))
            row = conn.execute(f"SELECT {columns} FROM student_profile WHERE id = 1").fetchone()
        if not row:
            return StudentProfile()
        return StudentProfile(
            name=row["name"],
            institution=row["institution"],
            language=row["language"],
            personality=row["personality"],
            teacher_gender=row["teacher_gender"],
            voice_accent=row["voice_accent"],
            education_level=row["education_level"],
            teaching_depth=row["teaching_depth"],
            session_duration_min=int(row["session_duration_min"]),
            camera_enabled=bool(row["camera_enabled"]),
            screen_share_enabled=bool(row["screen_share_enabled"]),
            strict_focus_mode=bool(row["strict_focus_mode"]),
            parent_accountability=bool(row["parent_accountability"]),
            parent_email=row["parent_email"],
            parent_phone=row["parent_phone"],
            smtp_host=row["smtp_host"],
            smtp_port=int(row["smtp_port"]),
            smtp_user=row["smtp_user"],
            share_to=row["share_to"] or ("sms" if row["parent_phone"] else "guardian"),
            student_email=row["student_email"],
            email_provider=row["email_provider"],
            onboarding_done=bool(row["onboarding_done"]),
            break_reminders=bool(row["break_reminders"]),
        )

    def save_profile(self, profile: StudentProfile) -> None:
        with self.db.connection() as conn:
            conn.execute(
                """
                UPDATE student_profile SET
                    name = ?,
                    institution = ?,
                    language = ?,
                    personality = ?,
                    teacher_gender = ?,
                    voice_accent = ?,
                    education_level = ?,
                    teaching_depth = ?,
                    session_duration_min = ?,
                    camera_enabled = ?,
                    screen_share_enabled = ?,
                    strict_focus_mode = ?,
                    parent_accountability = ?,
                    parent_email = ?,
                    parent_phone = ?,
                    smtp_host = ?,
                    smtp_port = ?,
                    smtp_user = ?,
                    share_to = ?,
                    student_email = ?,
                    email_provider = ?,
                    onboarding_done = ?,
                    break_reminders = ?,
                    updated_at = datetime('now')
                WHERE id = 1
                """,
                (
                    profile.name,
                    profile.institution,
                    profile.language,
                    profile.personality,
                    profile.teacher_gender,
                    profile.voice_accent,
                    profile.education_level,
                    profile.teaching_depth,
                    profile.session_duration_min,
                    int(profile.camera_enabled),
                    int(profile.screen_share_enabled),
                    int(profile.strict_focus_mode),
                    int(profile.parent_accountability),
                    profile.parent_email,
                    profile.parent_phone,
                    profile.smtp_host,
                    profile.smtp_port,
                    profile.smtp_user,
                    profile.share_to,
                    profile.student_email,
                    profile.email_provider,
                    int(profile.onboarding_done),
                    int(profile.break_reminders),
                ),
            )

    def add_material(
        self,
        title: str,
        file_path: str,
        material_type: str,
        raw_text: str,
        topics: list[str],
        questions: list[dict[str, Any]],
    ) -> int:
        with self.db.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO uploaded_materials
                    (title, file_path, material_type, raw_text, topics_json, questions_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    title,
                    file_path,
                    material_type,
                    raw_text,
                    json.dumps(topics, ensure_ascii=False),
                    json.dumps(questions, ensure_ascii=False),
                ),
            )
            return int(cur.lastrowid)

    def list_materials(self) -> list[dict[str, Any]]:
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM uploaded_materials ORDER BY created_at DESC"
            ).fetchall()
        results: list[dict[str, Any]] = []
        for r in rows:
            results.append(
                {
                    "id": r["id"],
                    "title": r["title"],
                    "file_path": r["file_path"],
                    "material_type": r["material_type"],
                    "raw_text": r["raw_text"],
                    "topics": json.loads(r["topics_json"]),
                    "questions": json.loads(r["questions_json"]),
                    "created_at": r["created_at"],
                }
            )
        return results

    def record_quiz_attempt(
        self,
        session_id: int | None,
        topic: str,
        question: str,
        student_answer: str,
        correct_answer: str,
        is_correct: bool,
    ) -> float:
        """Store quiz attempt and recompute topic mastery percentage."""
        with self.db.connection() as conn:
            conn.execute(
                """
                INSERT INTO quiz_attempts
                    (session_id, topic, question, student_answer, correct_answer, is_correct)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (session_id, topic, question, student_answer, correct_answer, int(is_correct)),
            )
            row = conn.execute(
                "SELECT attempts, correct FROM topic_mastery WHERE topic = ?",
                (topic,),
            ).fetchone()
            attempts = (row["attempts"] if row else 0) + 1
            correct = (row["correct"] if row else 0) + (1 if is_correct else 0)
            mastery_pct = round((correct / attempts) * 100.0, 1)
            needs_revision = 1 if mastery_pct < 60.0 else 0
            conn.execute(
                """
                INSERT INTO topic_mastery (topic, mastery_pct, attempts, correct, needs_revision, last_studied)
                VALUES (?, ?, ?, ?, ?, datetime('now'))
                ON CONFLICT(topic) DO UPDATE SET
                    mastery_pct = excluded.mastery_pct,
                    attempts = excluded.attempts,
                    correct = excluded.correct,
                    needs_revision = excluded.needs_revision,
                    last_studied = datetime('now')
                """,
                (topic, mastery_pct, attempts, correct, needs_revision),
            )
        return mastery_pct

    def get_all_mastery(self) -> list[dict[str, Any]]:
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM topic_mastery ORDER BY mastery_pct ASC, last_studied DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def save_note(self, session_id: int | None, title: str, content_md: str) -> int:
        with self.db.connection() as conn:
            cur = conn.execute(
                "INSERT INTO notes (session_id, title, content_md) VALUES (?, ?, ?)",
                (session_id, title, content_md),
            )
            return int(cur.lastrowid)

    def create_session(self, planned_minutes: int) -> int:
        with self.db.connection() as conn:
            cur = conn.execute(
                "INSERT INTO study_sessions (planned_minutes) VALUES (?)",
                (planned_minutes,),
            )
            return int(cur.lastrowid)

    def finish_session(
        self,
        session_id: int,
        completed_minutes: float,
        topics_covered: list[str],
        quiz_accuracy: float,
        warnings_count: int,
        status: str,
        connection=None,
    ) -> None:
        with (self.db.connection() if connection is None else nullcontext(connection)) as conn:
            conn.execute(
                """
                UPDATE study_sessions SET
                    completed_minutes = ?,
                    topics_covered = ?,
                    quiz_accuracy = ?,
                    warnings_count = ?,
                    status = ?,
                    ended_at = datetime('now')
                WHERE id = ?
                """,
                (
                    round(completed_minutes, 1),
                    json.dumps(topics_covered, ensure_ascii=False),
                    round(quiz_accuracy, 1),
                    warnings_count,
                    status,
                    session_id,
                ),
            )
