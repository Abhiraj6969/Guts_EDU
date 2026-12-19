"""SQLite database layer for GUTS EDU."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS student_profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    name TEXT NOT NULL DEFAULT 'Student',
    language TEXT NOT NULL DEFAULT 'Hinglish',
    personality TEXT NOT NULL DEFAULT 'Friendly',
    teacher_gender TEXT NOT NULL DEFAULT 'Female',
    voice_accent TEXT NOT NULL DEFAULT 'Indian (Hinglish)',
    education_level TEXT NOT NULL DEFAULT 'University',
    teaching_depth TEXT NOT NULL DEFAULT 'Detailed',
    session_duration_min INTEGER NOT NULL DEFAULT 60,
    camera_enabled INTEGER NOT NULL DEFAULT 0,
    screen_share_enabled INTEGER NOT NULL DEFAULT 0,
    strict_focus_mode INTEGER NOT NULL DEFAULT 0,
    parent_accountability INTEGER NOT NULL DEFAULT 0,
    parent_email TEXT NOT NULL DEFAULT '',
    smtp_host TEXT NOT NULL DEFAULT 'smtp.gmail.com',
    smtp_port INTEGER NOT NULL DEFAULT 587,
    smtp_user TEXT NOT NULL DEFAULT '',
    onboarding_done INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS uploaded_materials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    file_path TEXT NOT NULL,
    material_type TEXT NOT NULL, -- 'notes' | 'question_bank' | 'pdf'
    raw_text TEXT NOT NULL,
    topics_json TEXT NOT NULL DEFAULT '[]',
    questions_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS study_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    planned_minutes INTEGER NOT NULL,
    completed_minutes REAL NOT NULL DEFAULT 0,
    topics_covered TEXT NOT NULL DEFAULT '[]',
    quiz_accuracy REAL NOT NULL DEFAULT 0,
    warnings_count INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'active', -- 'active' | 'paused' | 'completed' | 'exited_early'
    started_at TEXT NOT NULL DEFAULT (datetime('now')),
    ended_at TEXT
);

CREATE TABLE IF NOT EXISTS topic_mastery (
    topic TEXT PRIMARY KEY,
    mastery_pct REAL NOT NULL DEFAULT 0.0,
    attempts INTEGER NOT NULL DEFAULT 0,
    correct INTEGER NOT NULL DEFAULT 0,
    needs_revision INTEGER NOT NULL DEFAULT 0,
    last_studied TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER,
    title TEXT NOT NULL,
    content_md TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (session_id) REFERENCES study_sessions(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS quiz_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER,
    topic TEXT NOT NULL,
    question TEXT NOT NULL,
    student_answer TEXT NOT NULL,
    correct_answer TEXT NOT NULL,
    is_correct INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (session_id) REFERENCES study_sessions(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    details TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS conversation_memory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role TEXT NOT NULL, -- 'user' | 'guts'
    content TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS conversation_archive (
    id INTEGER PRIMARY KEY,
    turns BLOB NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS passage_search USING fts5(title, heading, body,
    content='', tokenize='unicode61');
CREATE TABLE IF NOT EXISTS passage_locations (
    id INTEGER PRIMARY KEY, material_id INTEGER NOT NULL REFERENCES uploaded_materials(id),
    heading TEXT NOT NULL, page INTEGER, start_at INTEGER NOT NULL, length INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS passage_vectors (
    passage_id INTEGER PRIMARY KEY REFERENCES passage_locations(id) ON DELETE CASCADE, vector BLOB NOT NULL
);
CREATE INDEX IF NOT EXISTS passage_material ON passage_locations(material_id);
CREATE TABLE IF NOT EXISTS memory_summaries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    summary TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


class Database:
    """Thread-safe SQLite wrapper with schema initialization and helpers."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _init_schema(self) -> None:
        with self.connection() as conn:
            from app.education.practice_store import PRACTICE_SCHEMA
            from focus.report_queue import SCHEMA as REPORT_SCHEMA
            conn.executescript(SCHEMA_SQL + PRACTICE_SCHEMA + REPORT_SCHEMA)
            # Migrate existing DBs cleanly if new columns are missing
            existing = {
                r["name"]
                for r in conn.execute("PRAGMA table_info(student_profile)").fetchall()
            }
            migrations = {
                "institution":"TEXT NOT NULL DEFAULT ''",
                "share_to":"TEXT NOT NULL DEFAULT ''",
                "student_email":"TEXT NOT NULL DEFAULT ''",
                "email_provider":"TEXT NOT NULL DEFAULT 'gmail'",
                "break_reminders": "INTEGER NOT NULL DEFAULT 1",
                "parent_phone": "TEXT NOT NULL DEFAULT ''",
                "teacher_gender": "TEXT NOT NULL DEFAULT 'Female'",
                "voice_accent": "TEXT NOT NULL DEFAULT 'Indian (Hinglish)'",
                "smtp_host": "TEXT NOT NULL DEFAULT 'smtp.gmail.com'",
                "smtp_port": "INTEGER NOT NULL DEFAULT 587",
                "smtp_user": "TEXT NOT NULL DEFAULT ''",
            }
            for col, col_def in migrations.items():
                if col not in existing:
                    conn.execute(f"ALTER TABLE student_profile ADD COLUMN {col} {col_def}")
            conn.execute(
                "INSERT OR IGNORE INTO student_profile (id) VALUES (1)"
            )

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
