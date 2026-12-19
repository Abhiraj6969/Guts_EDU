"""One SQLite file per authenticated account. Display names never become paths."""

import hashlib
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from app.education.practice_store import PRACTICE_SCHEMA

SCHEMA = (
    """
CREATE TABLE IF NOT EXISTS turns(id TEXT PRIMARY KEY, question TEXT, answer TEXT, sources TEXT,filters TEXT);
CREATE TABLE IF NOT EXISTS passages(title TEXT,page INTEGER,section TEXT,body TEXT,vector BLOB,subject TEXT,curriculum TEXT);
CREATE TABLE IF NOT EXISTS memories(id TEXT PRIMARY KEY, kind TEXT NOT NULL, content TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS learner_profile(id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL);
"""
    + PRACTICE_SCHEMA
)


@contextmanager
def database(root, account):
    folder = Path(root) / "accounts"
    folder.mkdir(exist_ok=True, parents=True)
    name = hashlib.sha256(account.encode()).hexdigest()
    db = sqlite3.connect(folder / f"{name}.sqlite3", timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA secure_delete=ON")
    try:
        db.executescript(SCHEMA)
        with db:
            yield db
    finally:
        db.close()
