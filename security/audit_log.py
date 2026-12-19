"""Local audit log for tool calls, permissions, and focus events."""

from __future__ import annotations

from storage.database import Database


class AuditLogger:
    """Records transparent local events in SQLite."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def log(self, event_type: str, details: str) -> None:
        with self.db.connection() as conn:
            conn.execute(
                "INSERT INTO audit_log (event_type, details) VALUES (?, ?)",
                (event_type, details),
            )

    def recent(self, limit: int = 50) -> list[dict]:
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]
